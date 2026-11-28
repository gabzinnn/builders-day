"""Rotas públicas de previsão de chegada (Nível 1). Só validam e respondem; a conta está em app/previsao."""
import datetime as dt
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from app.guards import rate_limit
from app.previsao.modelo import iso
from app.previsao.a_pe import paradas_a_pe
from app.previsao.aproximacao import linhas_perto
from app.previsao.planejador import planejar_rotas
from app.previsao.caminhada import com_caminhos_a_pe
from app.previsao.modelo import ts
from app.previsao.rotas import indice, paradas_perto

router = APIRouter(prefix="/previsao", tags=["previsão"], dependencies=[Depends(rate_limit)])
ID = dict(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_\-]+$")


MODO = Query(None, pattern=r"^(aovivo|replay)$", description="aovivo (GPS atual da SMTR) ou replay; padrão: o do servidor")


def fonte(request: Request, modo: str | None):
    """(previsor, relógio, nome) do modo pedido, ou do padrão do servidor."""
    nome = modo or request.app.state.padrao
    if nome not in request.app.state.modos: raise HTTPException(404, f"Modo {nome} não está ligado neste servidor.")
    return (*request.app.state.modos[nome], nome)


def instante(relogio, feita_em: str | None):
    """feita_em informado, ou o agora do modo (real no ao vivo, simulado no replay). Sempre UTC."""
    if feita_em is None: return relogio.agora()
    try: t = dt.datetime.fromisoformat(feita_em.replace("Z", "+00:00"))
    except ValueError: raise HTTPException(422, "feita_em deve ser ISO 8601 em UTC, ex.: 2026-01-03T14:10:00Z")
    if t.tzinfo is None: raise HTTPException(422, "feita_em precisa de fuso (use Z para UTC)")
    return t.timestamp()


@router.get("")
def previsao(request: Request, id_veiculo: str = Query(**ID), stop_id: str = Query(**ID), feita_em: str | None = None, modo: str | None = MODO):
    """Quando o veículo chega ao ponto."""
    p, relogio, nome = fonte(request, modo)
    T = instante(relogio, feita_em)
    t = p.preve(id_veiculo, stop_id, T)
    if t is None: raise HTTPException(404, "Sem previsão: veículo sem posição recente no traçado, ou o ponto não está à frente dele.")
    return {"modo": nome, "feita_em": iso(T), "id_veiculo": id_veiculo, "stop_id": stop_id, "chegada_prevista": iso(t), "minutos": round((t - T) / 60, 1)}


@router.get("/ponto")
def proximos(request: Request, stop_id: str = Query(**ID), feita_em: str | None = None, limite: int = Query(10, ge=1, le=30), modo: str | None = MODO):
    """Próximos veículos a chegar no ponto, em ordem de chegada (horizonte de 30 min)."""
    p, relogio, nome = fonte(request, modo)
    T = instante(relogio, feita_em)
    chegadas = p.proximos(stop_id, T)[:limite]
    try:   # atraso lançado pelo operador soma na chegada da linha (D-015)
        from app.ocorrencia import ativas, atraso_da_linha
        casos = ativas(request.app.state, nome)
        chegadas = sorted((t + atraso_da_linha(casos, serv) * 60, v, serv) for t, v, serv in chegadas)
    except Exception: pass
    def com_posicao(v):
        pos = p.posicao_gps(v, T)
        return {"lat": pos[0], "lng": pos[1]} if pos else {}   # para o mapa; campos opcionais
    return {"modo": nome, "feita_em": iso(T), "stop_id": stop_id, "fonte": "SMTR, Prefeitura do Rio de Janeiro",
            "chegadas": [{"id_veiculo": v, "servico": serv, "chegada_prevista": iso(t), "minutos": round((t - T) / 60, 1), **com_posicao(v)}
                         for t, v, serv in chegadas]}


@router.get("/linhas")
def linhas(request: Request, modo: str | None = MODO):
    """Linhas com ônibus agora no modo, e uma sugestão de ponto com ônibus chegando para a tela abrir."""
    p, relogio, nome = fonte(request, modo)
    return {"modo": nome, "linhas": p.linhas_ativas(), "sugestao": p.sugestao(relogio.agora())}


@router.get("/linhas/{servico}")
def pontos_da_linha(request: Request, servico: str = Path(**ID)):
    """Sentidos da linha e os pontos de cada um, na ordem do trajeto."""
    p, _, _ = fonte(request, None)   # traçado e pontos vêm do modelo, iguais nos dois modos
    sentidos = p.pontos_da_linha(servico)
    if not sentidos: raise HTTPException(404, "Linha não encontrada.")
    return {"servico": servico, "sentidos": sentidos}


LAT, LNG = dict(ge=-23.2, le=-22.6), dict(ge=-43.9, le=-42.9)   # só o município do Rio e arredores
RAIO_AMPLIADO = (1000, 1500)   # m até o ponto e do ponto ao destino quando a busca normal (600/800) não acha nada


@router.get("/pontos-proximos")
def pontos_proximos(request: Request, lat: float = Query(**LAT), lng: float = Query(**LNG), raio: int = Query(500, ge=50, le=5000), limite: int = Query(5, ge=1, le=20),
                    servico: str | None = Query(None, **ID)):
    """Pontos de ônibus perto de uma posição, do mais perto para o mais longe, em metros ANDANDO pelas ruas (app/previsao/a_pe.py):
    um ponto do outro lado da água não conta como perto. Com `servico`, só os pontos dessa linha (raio até 5 km); sem, até 1,5 km."""
    p, _, _ = fonte(request, None)   # pontos vêm do modelo, iguais nos dois modos
    nomes, ix = p.catalogo["nomes"], indice(p)
    if servico:
        da_linha = {sid for s in p.catalogo["linhas"].get(servico, {}) for sid, _ in p.pontos.get(s, ())}
        perto = [(sid, m) for sid, m in paradas_a_pe(p, lat, lng, raio) if sid in da_linha][:limite]
    else:
        perto = paradas_a_pe(p, lat, lng, min(raio, 1500))[:limite]
    return {"pontos": [{"stop_id": sid, "nome": nomes.get(sid, sid), "lat": ix["coords"][sid][0], "lng": ix["coords"][sid][1], "metros": round(m)}
                       for sid, m in perto]}


@router.get("/rotas")
def rotas(request: Request, origem_lat: float = Query(**LAT), origem_lng: float = Query(**LNG), destino_lat: float = Query(**LAT), destino_lng: float = Query(**LNG),
          feita_em: str | None = None, limite: int = Query(8, ge=1, le=20), baldeacao: bool = False, modo: str | None = MODO):
    """Rotas da origem ao destino com os ônibus que estão chegando, da mais rápida para a mais lenta.
    O tempo é porta a porta: andar até o ponto, esperar, ir no ônibus e andar até o destino.
    Por padrão só rotas diretas; com `baldeacao=true` entram também as com uma troca de linha (`trocas` diz quantas).
    Perna sem ônibus visível agora sai pela frequência medida no GPS, com `estimado: true`. `explicacao` diz a rota em texto simples."""
    p, relogio, nome = fonte(request, modo)
    T = instante(relogio, feita_em)
    origem, destino = (origem_lat, origem_lng), (destino_lat, destino_lng)
    trocas = 1 if baldeacao else 0
    lista, ampliado = planejar_rotas(p, origem, destino, T, limite, max_trocas=trocas), False
    if not lista:   # destino grande ou mal servido: aceita andar mais antes de dizer que não há rota
        lista, ampliado = planejar_rotas(p, origem, destino, T, limite, max_trocas=trocas, raio_origem=RAIO_AMPLIADO[0], raio_destino=RAIO_AMPLIADO[1]), True
    try: lista = _com_status(request, lista, T, nome)
    except Exception: pass   # o status é interpretação extra: se falhar, a rota sai sem ele
    try: com_caminhos_a_pe(lista, origem, destino)   # desenho a pé pelas ruas (D-016); falha vira reta aproximada
    except Exception: pass
    return {"modo": nome, "feita_em": iso(T), "fonte": "SMTR, Prefeitura do Rio de Janeiro", "rotas": lista, "raio_ampliado": ampliado and bool(lista)}


STATUS_JANELA_S = 1800   # eventos dos últimos 30 min valem para o status


SAIU_TARDE_FATOR, SAIU_TARDE_FOLGA_MIN = 1.5, 5


def status_do_onibus(eventos, decisoes, v, servico, T, caos=(), espera_min=None, intervalo_min=None):
    """Interpreta o estado de um ônibus com o que o detector e o operador já registraram até T (nada do futuro):
    relato aprovado da linha > atraso do veículo (via lenta = trânsito; só ele lento = possível problema) > no horário."""
    for c in sorted(caos, key=lambda c: c.get("recomendacao") != "evitar_rota"):   # relato do operador vem primeiro; "evitar" antes de tudo
        if c.get("servico") == servico and c.get("aviso") and c.get("recomendacao") == "evitar_rota":
            return {"codigo": "evitar", "texto": f"Evite esta rota se puder: {c['categoria']} (“{c['motivo']}”). Deve atrasar cerca de {c['impacto_min']} min."}
        if c.get("servico") == servico and c.get("aviso"):
            return {"codigo": "relato", "texto": f"Relato da operação: {c['categoria']} (“{c['motivo']}”). Deve atrasar cerca de {c['impacto_min']} min."}
    recentes = [e for e in eventos.values() if e.get("detectado_em") and T - STATUS_JANELA_S <= ts(e["detectado_em"]) <= T]
    for e in recentes:
        d = decisoes.get(e.get("id_evento"))
        if e.get("servico") == servico and d and d.get("decisao_humana") in ("aceitou", "ajustou"):
            return {"codigo": "relato", "texto": "Aviso da operação para esta linha"}
    for e in sorted(recentes, key=lambda e: e["detectado_em"], reverse=True):
        if not v or e.get("id_veiculo") != v: continue
        if e.get("tipo") == "atraso":
            if "parece a via" in e.get("descricao", "").lower():
                return {"codigo": "transito", "texto": "Atrasado por trânsito: os outros ônibus no trecho também estão lentos"}
            return {"codigo": "problema_veiculo", "texto": "Atrasado: só este ônibus está lento com o trânsito fluindo (possível problema no ônibus, sem relato da operação)"}
        if e.get("tipo") in ("nao_saiu", "viagem_nao_realizada", "partida_atrasada"):
            return {"codigo": "saiu_tarde", "texto": "Saiu mais tarde que o previsto"}
    # Saiu mais tarde: a espera pelo próximo já passa bem do intervalo normal da linha, então o anterior passou há ainda mais tempo.
    if espera_min is not None and intervalo_min and espera_min > max(SAIU_TARDE_FATOR * intervalo_min, intervalo_min + SAIU_TARDE_FOLGA_MIN):
        return {"codigo": "saiu_tarde", "texto": f"Saiu mais tarde: a espera é de ~{round(espera_min)} min e o normal da linha é um a cada ~{intervalo_min} min"}
    return {"codigo": "no_horario", "texto": "No horário"}


def _com_status(request, lista, T, modo="replay"):
    """Status de cada ônibus e, com ocorrência lançada pelo operador, os minutos a mais somados à chegada e ao tempo total
    (as rotas são reordenadas). Eventos do detector só existem no replay."""
    from app.ocorrencia import ativas, atraso_da_linha
    reg = getattr(request.app.state, "registro", None)
    eventos, decisoes = (reg.eventos, reg.decisoes) if reg is not None and modo == "replay" else ({}, {})
    caos = ativas(request.app.state, modo)
    for r in lista:
        extra_rota = 0
        for perna in r.get("pernas", []):
            extra = atraso_da_linha(caos, perna.get("servico"))
            extra_rota = max(extra_rota, extra)
            for k, o in enumerate(perna.get("onibus", [])):
                if extra:
                    o["atraso_operacao_min"] = extra
                    for campo in ("chega_embarque", "chega_destino"): o[campo] = iso(ts(o[campo]) + extra * 60)
                    o["minutos_ate_embarque"] = round(o["minutos_ate_embarque"] + extra, 1)
                    if "minutos_total" in o: o["minutos_total"] = round(o["minutos_total"] + extra, 1)
                if not o.get("estimado"):
                    o["status"] = status_do_onibus(eventos, decisoes, o.get("id_veiculo"), perna.get("servico"), T, caos,
                                                   o["minutos_ate_embarque"] if k == 0 else None, o.get("intervalo_tipico_min"))
        if extra_rota:
            r["minutos_total"] = round(r["minutos_total"] + extra_rota, 1)
            r["atraso_operacao_min"] = extra_rota
            if r.get("explicacao"): r["explicacao"] += f" A operação informou atraso de ~{extra_rota} min nessa linha; o tempo já inclui isso."
    lista.sort(key=lambda r: r["minutos_total"])
    return lista


@router.get("/linhas-perto")
def linhas_que_aproximam(request: Request, origem_lat: float = Query(**LAT), origem_lng: float = Query(**LNG), destino_lat: float = Query(**LAT),
                         destino_lng: float = Query(**LNG), limite: int = Query(6, ge=1, le=12), modo: str | None = MODO):
    """Linhas que passam perto da origem e deixam a pessoa o mais perto possível do destino (andar + ônibus, sem a espera).
    Serve quando não há rota porta a porta e para a tela "por linha" abrir nas linhas certas. `onibus_no_ar` = ônibus da linha
    naquele sentido agora; linhas sem nenhum vão para o fim da lista."""
    p, relogio, nome = fonte(request, modo)
    T = relogio.agora()
    return {"modo": nome, "linhas": linhas_perto(p, (origem_lat, origem_lng), (destino_lat, destino_lng), T, limite)}


_feed = {}   # (modo, bloco de 30 s) -> (lista, bytes): o feed inteiro custa ~1 s, refeito no máximo a cada 30 s


@router.get("/gtfs-rt/trip-updates")
def gtfs_rt_trip_updates(request: Request, formato: str = Query("pb", pattern=r"^(pb|json)$"), modo: str | None = MODO):
    """Nosso feed GTFS-realtime (Trip Updates): chegada prevista de cada ônibus nos próximos pontos.
    pb = protobuf padrão (Moovit, Google Maps e afins leem); json = o mesmo conteúdo legível.
    Só leitura e sem dado pessoal (veículo, linha, ponto e horário). No replay o horário é o simulado."""
    from fastapi.responses import Response
    from app.previsao import gtfsrt
    p, relogio, nome = fonte(request, modo)
    T = int(relogio.agora()); chave = (nome, T // 30)
    if chave not in _feed:
        _feed.clear()
        lista = gtfsrt.previsoes(p, T)
        _feed[chave] = (T, lista, gtfsrt.trip_updates(lista, T, gtfsrt.route_por_linha()))
    T, lista, dados = _feed[chave]
    if formato == "json":
        return {"modo": nome, "simulado": nome == "replay", "feita_em": iso(T), "fonte": "Previsão do No Ponto sobre o GPS da SMTR, Prefeitura do Rio de Janeiro",
                "viagens": [{**x, "paradas": [{"stop_id": s, "chegada_prevista": iso(t)} for s, t in x["paradas"]]} for x in lista]}
    return Response(dados, media_type="application/x-protobuf", headers={"Cache-Control": "max-age=30"})
