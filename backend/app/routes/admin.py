"""Área da Prefeitura (/admin/*): tudo exige login com o papel `prefeitura` (guard `exigir_admin`), que não é o do operador.
Só a Prefeitura cria contas de operador (POST /admin/operadores, com a service role do Supabase, só no servidor).
Sem token: 401. Conta sem o papel: 403. Somente leitura, sem dado pessoal de passageiro. Toda resposta diz o modo."""
import time
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.guards import prefeitura as exigir_admin
from app.prefeitura.chat import PERGUNTAS, Auditoria, responder, texto_boletim
from app.prefeitura.dados import Dados

router = APIRouter(prefix="/admin", tags=["prefeitura"])
LINHA = dict(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_\-]+$")


def _dados(request: Request) -> Dados: return Dados(request.app.state)


def _auditoria(request: Request) -> Auditoria:
    if getattr(request.app.state, "auditoria_chat", None) is None: request.app.state.auditoria_chat = Auditoria()
    return request.app.state.auditoria_chat


def _com_modo(d: Dados, corpo: dict) -> dict: return {"modo": d.modo, "horario_dos_dados": d.horario} | corpo


@router.get("/kpis")
def kpis(request: Request, quem: str = Depends(exigir_admin)):
    """Cache de 20 s (relógio real): a tela consulta sempre e o cálculo da precisão é pesado."""
    cache = getattr(request.app.state, "_kpis_cache", None)
    if cache and time.time() - cache[0] < 20: return cache[1]
    resultado = _dados(request).kpis()
    request.app.state._kpis_cache = (time.time(), resultado)
    return resultado


@router.get("/ocorrencias")
def ocorrencias(request: Request, quem: str = Depends(exigir_admin), linha: str | None = Query(None, **LINHA),
                tipo: Literal["buraco", "atraso", "comboio", "desvio", "viagem_nao_realizada"] | None = None,
                gravidade: Literal["baixa", "media", "alta"] | None = None, ultimas_horas: float | None = Query(None, gt=0, le=24)):
    d = _dados(request)
    lista = d.ocorrencias(linha=linha, tipo=tipo, gravidade_min=gravidade, desde=d.T - ultimas_horas * 3600 if ultimas_horas else None)
    return _com_modo(d, {"total": len(lista), "ocorrencias": list(reversed(lista))[:300]})


@router.get("/incidentes")
def incidentes(request: Request, quem: str = Depends(exigir_admin)):
    d = _dados(request)
    return _com_modo(d, {"incidentes": d.incidentes()})


@router.get("/recomendacoes")
def recomendacoes(request: Request, quem: str = Depends(exigir_admin)):
    d = _dados(request)
    return _com_modo(d, {"recomendacoes": d.recomendacoes()})


@router.get("/auditoria")
def auditoria(request: Request, quem: str = Depends(exigir_admin)):
    d = _dados(request)
    return _com_modo(d, {"trilha": d.auditoria(_auditoria(request).itens)[:300]})


@router.get("/saude")
def saude(request: Request, quem: str = Depends(exigir_admin)):
    d = _dados(request)
    return _com_modo(d, d.saude())


@router.get("/boletim")
def boletim(request: Request, quem: str = Depends(exigir_admin), formato: Literal["json", "txt"] = "json"):
    d = _dados(request)
    texto, numeros = texto_boletim(d)
    if formato == "txt":
        return PlainTextResponse(texto, headers={"Content-Disposition": 'attachment; filename="boletim-no-ponto.txt"'})
    return _com_modo(d, {"texto": texto, "numeros": numeros})


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=3, max_length=500)


@router.get("/chat/perguntas")
def perguntas_prontas(quem: str = Depends(exigir_admin)):
    return {"perguntas": list(PERGUNTAS.values())}


@router.post("/chat")
def chat(request: Request, corpo: Pergunta, quem: str = Depends(exigir_admin)):
    """Pergunte aos dados: resposta em blocos validados (nunca HTML), números verificados e gravada para auditoria."""
    d = _dados(request)
    try:
        return responder(corpo.pergunta, d, _auditoria(request), quem=quem).model_dump()
    except Exception as e:   # nunca 500 no chat: responde sem IA e diz o motivo
        print("prefeitura: /admin/chat falhou, respondendo sem IA:", type(e).__name__, str(e)[:200])
        r = responder(corpo.pergunta, d, None, quem=quem, usar_modelo=False)
        r.conclusao = "A IA teve um problema agora; respondi sem ela. " + r.conclusao
        return r.model_dump()


# --- Cadastro de operadores (só a Prefeitura) ---
import json, os, urllib.error, urllib.request
from fastapi import HTTPException


class NovoOperador(BaseModel):
    nome: str = Field(min_length=2, max_length=60)
    email: str = Field(min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    senha: str = Field(min_length=8, max_length=72)


def _supabase_admin(metodo: str, caminho: str, corpo: dict | None = None):
    url, chave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not chave: raise HTTPException(503, "Cadastro de operador não configurado no servidor.")
    pedido = urllib.request.Request(f"{url.rstrip('/')}/auth/v1/admin/{caminho}", method=metodo,
                                    data=json.dumps(corpo).encode() if corpo is not None else None,
                                    headers={"apikey": chave, "Authorization": f"Bearer {chave}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=15) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 422: raise HTTPException(409, "Já existe uma conta com esse e-mail.")
        raise HTTPException(502, "O Supabase recusou o pedido. Tente de novo.")
    except (urllib.error.URLError, TimeoutError): raise HTTPException(503, "Não foi possível falar com o Supabase agora.")


def _operador_publico(u: dict) -> dict:
    """Só o que a tela precisa: nome, e-mail (quem cadastrou precisa conferir) e quando foi criado."""
    return {"id": u.get("id"), "nome": (u.get("user_metadata") or {}).get("nome", ""), "email": u.get("email", ""), "criado_em": u.get("created_at", "")}


@router.get("/operadores")
def listar_operadores(quem: str = Depends(exigir_admin)):
    dados = _supabase_admin("GET", "users?per_page=200")
    usuarios = dados.get("users", []) if isinstance(dados, dict) else []
    return {"operadores": [_operador_publico(u) for u in usuarios if (u.get("app_metadata") or {}).get("papel") == "operador"]}


@router.post("/operadores", status_code=201)
def criar_operador(corpo: NovoOperador, quem: str = Depends(exigir_admin)):
    """Cria a conta já confirmada e com o papel de operador. A senha vai só para o Supabase (nunca é gravada aqui)."""
    u = _supabase_admin("POST", "users", {"email": corpo.email.strip().lower(), "password": corpo.senha, "email_confirm": True,
                                          "app_metadata": {"papel": "operador"}, "user_metadata": {"nome": corpo.nome.strip(), "criado_por": quem}})
    return _operador_publico(u)
