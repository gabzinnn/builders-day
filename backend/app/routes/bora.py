"""Rota pública do Bora (agente do cidadão). Exceção registrada em docs/seguranca-lgpd.md: chama IA sem login,
com limite por IP, teto global por hora, entrada validada e só ferramentas de leitura de dado público."""
import collections
import re
import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.bora import FontesBora, conversar

router = APIRouter(tags=["bora"])
LIMITE_POR_MINUTO = 6
_acessos = collections.defaultdict(collections.deque)
ID = r"^[A-Za-z0-9_\-]+$"


class Turno(BaseModel):
    papel: Literal["cidadao", "bora"]
    texto: str = Field(max_length=400)


class Preferencias(BaseModel):
    evitar_linhas: list[str] = Field(default=[], max_length=10)
    caminhada_max_m: int = Field(default=600, ge=100, le=1500)
    prioridade: Literal["mais_rapido", "menos_caminhada"] = "mais_rapido"


class Posicao(BaseModel):
    lat: float = Field(ge=-23.2, le=-22.6)
    lng: float = Field(ge=-43.9, le=-42.9)


class Pedido(BaseModel):
    mensagem: str = Field(min_length=2, max_length=300)
    historico: list[Turno] = Field(default=[], max_length=8)
    preferencias: Preferencias = Preferencias()
    posicao: Posicao | None = None          # só nesta resposta; nunca vai para o modelo nem fica guardada
    modo: Literal["aovivo", "replay"] | None = None


def _limite(request: Request):
    ip = request.client.host if request.client else "?"
    agora, fila = time.monotonic(), _acessos[ip]
    while fila and agora - fila[0] > 60: fila.popleft()
    if len(fila) >= LIMITE_POR_MINUTO: raise HTTPException(429, "Muitas perguntas seguidas. Espere um minuto.")
    fila.append(agora)


@router.post("/bora")
def bora(request: Request, pedido: Pedido):
    _limite(request)
    if any(not re.match(ID, x) for x in pedido.preferencias.evitar_linhas):
        raise HTTPException(422, "Linha inválida nas preferências.")
    nome = pedido.modo or request.app.state.padrao
    if nome not in request.app.state.modos: raise HTTPException(404, f"Modo {nome} não está ligado.")
    previsor, relogio = request.app.state.modos[nome]
    posicao = (pedido.posicao.lat, pedido.posicao.lng) if pedido.posicao else None
    fontes = FontesBora(previsor, relogio.agora(), getattr(request.app.state, "registro", None), posicao, nome)
    resultado = conversar(pedido.mensagem, [t.model_dump() for t in pedido.historico],
                          pedido.preferencias.model_dump(), fontes)
    return resultado | {"modo": nome, "fonte": "SMTR, Prefeitura do Rio de Janeiro"}
