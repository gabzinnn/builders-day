"""Rotas do operador (Níveis 2 e 3): fila de alertas triados e decisão humana. Todas exigem login."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, Field

from app.eventos.regras import iso
from app.guards import operador

router = APIRouter(tags=["operador"])
ID = dict(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_\-]+$")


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
        "decisao": dec,
    }


@router.get("/eventos")
def eventos(request: Request, quem: str = Depends(operador), limite: int = 50):
    """Fila: sem decisão primeiro; dentro dela, o que precisa de olho humano; depois os mais novos."""
    reg = request.app.state.registro
    fila = [_alerta(reg, i) for i in reg.eventos if i in reg.triagens]   # só o que a triagem já viu
    pendentes = [a for a in fila if a["decisao"] is None]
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
    }
    reg.salvar_decisao(decisao)
    return decisao
