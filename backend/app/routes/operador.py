"""Rotas do operador (Níveis 2 e 3): fila de alertas triados e decisão humana, com login.
E a rota pública dos avisos: só o que uma pessoa aprovou chega ao passageiro."""
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.entregas import DECISOES, EVENTOS, concordancia, csv_texto, selecionar
from app.eventos.regras import iso
from app.guards import operador, rate_limit

router = APIRouter(tags=["operador"])
ID = dict(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_\-]+$")
AVISO_VALIDADE_S = 30 * 60   # aviso aprovado fica no ar por 30 min (tempo real) depois da decisão


class Decisao(BaseModel):
    decisao_humana: Literal["aceitou", "rejeitou", "ajustou"]
    texto_final: str = Field(default="", max_length=280)


def _alerta(reg, id_evento):
    ev, tri, dec = reg.eventos[id_evento], reg.triagens.get(id_evento), reg.decisoes.get(id_evento)
    parecer = (tri or {}).get("parecer")
    return ev | {
        "situacao_triagem": tri["situacao"] if tri else "na_fila",
        "triagem": None if not parecer else {
            "modelo_triagem": tri["modelo_triagem"], "confianca_triagem": parecer["confianca_triagem"],
            "recomendacao": parecer["recomendacao"], "texto_sugerido": parecer["texto_sugerido"],
            "justificativa": parecer["justificativa"], "nivel_comunicacao": parecer["nivel_comunicacao"],
            "acao_operacional": parecer["acao_operacional"]},
        "precisa_olho_humano": bool(parecer and parecer["precisa_olho_humano"]) or (tri or {}).get("situacao") != "ok",
        "passos": (tri or {}).get("passos", []),       # "O que o agente investigou"
        "revisao": (tri or {}).get("revisao"),         # parecer do revisor (outro modelo)
        "problemas_guarda": (tri or {}).get("problemas_guarda", []),
        "motivo_sem_parecer": (tri or {}).get("motivo", ""),
        "decisao": dec,
    }


@router.get("/eventos")
def eventos(request: Request, quem: str = Depends(operador), limite: int = 50, todas: bool = False):
    """Fila: sem decisão primeiro; dentro dela, o que precisa de olho humano; depois os mais novos.
    Pendentes só da volta atual do replay (o registro guarda as execuções anteriores, que ficam no eventos.csv
    mas não poluem a fila); `todas=true` mostra tudo. Decididos aparecem sempre."""
    reg = request.app.state.registro
    op = getattr(request.app.state, "operacao", None)
    atual = f"{op.execucao}-v{op.volta}-" if op else ""
    fila = [_alerta(reg, i) for i in reg.eventos if i in reg.triagens]   # só o que a triagem já viu
    pendentes = [a for a in fila if a["decisao"] is None and (todas or a["id_evento"].startswith(atual))]
    pendentes.sort(key=lambda a: a["detectado_em"], reverse=True)
    pendentes.sort(key=lambda a: not a["precisa_olho_humano"])
    decididos = sorted((a for a in fila if a["decisao"]), key=lambda a: a["decisao"]["decidido_em"], reverse=True)
    return (pendentes + decididos)[: max(1, min(limite, 200))]


@router.post("/triagem/{id_evento}")
def decidir(request: Request, corpo: Decisao, id_evento: str = Path(**ID), quem: str = Depends(operador)):
    """Registra a decisão humana nas colunas de decisoes.csv. O operador vem do login, não do corpo."""
    reg = request.app.state.registro
    if id_evento not in reg.eventos: raise HTTPException(404, "Alerta não encontrado.")
    tri = reg.triagens.get(id_evento) or {}
    parecer = tri.get("parecer") or {}
    sugerido = parecer.get("texto_sugerido", "")
    if corpo.decisao_humana == "ajustou" and not corpo.texto_final.strip():
        raise HTTPException(422, "Para ajustar, escreva o texto final.")
    decisao = {
        "id_evento": id_evento, "avaliado_em": tri.get("avaliado_em", ""), "modelo_triagem": tri.get("modelo_triagem", ""),
        "confianca_triagem": parecer.get("confianca_triagem", ""), "recomendacao": parecer.get("recomendacao", ""),
        "texto_sugerido": sugerido, "justificativa": parecer.get("justificativa", ""),
        "decisao_humana": corpo.decisao_humana, "operador": quem, "decidido_em": iso(request.app.state.replay.agora()),
        "texto_final": sugerido if corpo.decisao_humana == "aceitou" else corpo.texto_final.strip(),
        "publicado_em_real": time.time(),   # fora do CSV; controla quanto tempo o aviso fica no ar
    }
    reg.salvar_decisao(decisao)
    return decisao


@router.get("/avisos", dependencies=[Depends(rate_limit)])
def avisos(request: Request, servico: str = Query(**ID), stop_id: str | None = Query(None, **ID), modo: Literal["replay", "aovivo"] = "replay"):
    """Público: avisos que a operadora aceitou ou ajustou para a linha, dos últimos 30 min.
    Primeiro os do ponto pedido. Nada sem decisão humana vai para o passageiro."""
    reg, agora = request.app.state.registro, time.time()
    nomes = request.app.state.previsor.catalogo["nomes"]
    saida = []
    for d in (reg.decisoes.values() if modo == "replay" else ()):   # alertas triados só existem no replay
        ev = reg.eventos.get(d["id_evento"], {})
        if ev.get("servico") != servico or d["decisao_humana"] == "rejeitou" or not d.get("texto_final"): continue
        if agora - d.get("publicado_em_real", 0) > AVISO_VALIDADE_S: continue
        saida.append({"id_evento": d["id_evento"], "tipo": ev["tipo"], "stop_id": ev.get("stop_id", ""),
                      "ponto": nomes.get(ev.get("stop_id", ""), ""), "texto": d["texto_final"],
                      "aprovado_em": d["decidido_em"], "aprovado_por_humano": True})
    saida += avisos_do_caos(request, servico, modo)
    saida.sort(key=lambda a: a["aprovado_em"], reverse=True)
    saida.sort(key=lambda a: a["stop_id"] != stop_id)
    return {"servico": servico, "modo": modo, "avisos": saida[:5]}


def avisos_do_caos(request: Request, servico: str, modo: str = "replay") -> list[dict]:
    """Motivos lançados pelo operador do ônibus (modo caos e ocorrências) que valem agora no modo: já são decisão humana."""
    from app.ocorrencia import ativas
    return [{"id_evento": f"caos-{c['servico']}-{c['inicio']}", "tipo": "relato_operacao", "stop_id": c["stop_id"], "ponto": c["ponto"],
             "texto": c["aviso"], "aprovado_em": c["inicio"], "aprovado_por_humano": True}
            for c in ativas(request.app.state, modo) if c["servico"] == servico and c.get("aviso")]


class PedidoCaos(BaseModel):
    servico: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_\-]+$")
    motivo: str = Field(min_length=3, max_length=200)   # obrigatório: vai ao passageiro, interpretado (app/motivo.py)


@router.post("/operador/caos")
def caos(request: Request, corpo: PedidoCaos, quem: str = Depends(operador)):
    """Modo caos (só operador): remove do replay os próximos ônibus da linha num ponto, para provocar um
    buraco e ver detector, triagem, revisor e decisão humana reagirem ao vivo. Desfeito quando o replay recomeça."""
    op = getattr(request.app.state, "operacao", None)
    if op is None: raise HTTPException(503, "O replay não está rodando.")
    try: return op.caos.remover_onibus(corpo.servico, quem, corpo.motivo)
    except LookupError as e: raise HTTPException(404, str(e))
    except ValueError as e: raise HTTPException(409, str(e))


class PedidoOcorrencia(PedidoCaos):
    modo: Literal["replay", "aovivo"] = "replay"


@router.post("/operador/ocorrencia")
def ocorrencia(request: Request, corpo: PedidoOcorrencia, quem: str = Depends(operador)):
    """Atraso por um motivo, sem tirar ônibus: a IA interpreta o motivo, compara com o trânsito medido na linha
    e diz quanto deve atrasar e se vale evitar a rota. Vai ao passageiro (/avisos e status no card da rota)."""
    if corpo.modo == "aovivo":   # ao vivo: horário real, vale 1 h (não depende do replay)
        from app.ocorrencia import MAX_AOVIVO, VALIDADE_AOVIVO_S, ativas, novo_caso
        if "aovivo" not in request.app.state.modos: raise HTTPException(503, "O ao vivo não está ligado neste servidor.")
        prev, relogio = request.app.state.modos["aovivo"]
        if corpo.servico not in prev.catalogo["linhas"]: raise HTTPException(404, "Linha não encontrada.")
        if len(ativas(request.app.state, "aovivo")) >= MAX_AOVIVO: raise HTTPException(409, f"Já há {MAX_AOVIVO} ocorrências ativas no ao vivo.")
        caso = novo_caso(prev, relogio.agora(), corpo.servico, quem, corpo.motivo) | {"modo": "aovivo", "volta": 0, "expira_em": time.time() + VALIDADE_AOVIVO_S}
        if not hasattr(request.app.state, "ocorrencias_aovivo"): request.app.state.ocorrencias_aovivo = []
        request.app.state.ocorrencias_aovivo.append(caso)
        return caso
    op = getattr(request.app.state, "operacao", None)
    if op is None: raise HTTPException(503, "O replay não está rodando.")
    try: return op.caos.lancar_ocorrencia(corpo.servico, quem, corpo.motivo)
    except LookupError as e: raise HTTPException(404, str(e))
    except ValueError as e: raise HTTPException(409, str(e))


@router.get("/operador/caos")
def caos_ativos(request: Request, quem: str = Depends(operador)):
    op = getattr(request.app.state, "operacao", None)
    from app.ocorrencia import ativas
    return {"ativos": [{k: v for k, v in c.items() if k != "inicio_epoch"} for c in (op.caos.ativos if op else [])],
            "ocorrencias": [*ativas(request.app.state, "aovivo"), *(op.caos.ocorrencias if op else [])]}


@router.get("/operador/exportar/{arquivo}", response_class=PlainTextResponse)
def exportar(request: Request, arquivo: Literal["eventos.csv", "decisoes.csv"], quem: str = Depends(operador)):
    """eventos.csv ou decisoes.csv nas colunas oficiais, direto do registro (sem os eventos do modo caos)."""
    eventos, decisoes = selecionar(request.app.state.registro)
    texto = csv_texto(EVENTOS, eventos) if arquivo == "eventos.csv" else csv_texto(DECISOES, decisoes)
    return PlainTextResponse(texto, media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="{arquivo}"'})


@router.get("/operador/concordancia")
def concordancia_ia_operadora(request: Request, quem: str = Depends(operador)):
    """Concordância entre a IA e a operadora (meta da Prefeitura: 85%), total, por tipo e o placar do revisor."""
    return concordancia(request.app.state.registro)
