"""Conta do passageiro (opcional): consentimento, preferências e rotina. Tudo exige login e o consentimento
explícito vem antes de guardar qualquer dado. A pessoa vê e apaga os próprios dados quando quiser."""
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from app.agenda import DIA, MARCOS_PADRAO, analisar, cartao_do_email, email_configurado, enviar_email, texto_do_aviso, texto_do_problema
from app.guards import cidadao
from app.routes.bora import Preferencias

router = APIRouter(prefix="/conta", tags=["conta"])
ID = re.compile(r"^[A-Za-z0-9_\-]{1,40}$")
DIAS = Literal["seg", "ter", "qua", "qui", "sex", "sab", "dom"]


class Lugar(BaseModel):
    stop_id: str = Field(min_length=1, max_length=40)
    nome: str = Field(min_length=1, max_length=120)

    @field_validator("stop_id")
    @classmethod
    def _id(cls, v):
        if not ID.match(v): raise ValueError("stop_id inválido")
        return v


class Baldeacao(BaseModel):
    """Segundo ônibus da rotina: a pessoa desce do primeiro em `destino` da rotina, anda `minutos_troca` e pega `linha` em `embarque`."""
    linha: str = Field(min_length=1, max_length=40)
    embarque: Lugar
    destino: Lugar
    minutos_troca: int = Field(default=2, ge=0, le=30)

    @field_validator("linha")
    @classmethod
    def _linha(cls, v):
        if not ID.match(v): raise ValueError("linha inválida")
        return v


class Rotina(BaseModel):
    nome: str = Field(min_length=2, max_length=40)                 # "Ida para o trabalho"
    origem: Lugar
    destino: Lugar
    linha: str | None = Field(default=None, max_length=40)       # opcional: a linha que a pessoa costuma pegar
    dias: list[DIAS] = Field(min_length=1, max_length=7)
    hora: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")      # hora do Rio em que quer pegar o ônibus
    minutos_ate_o_ponto: int = Field(ge=0, le=120)                # caminhada de casa até o ponto (obrigatório)
    baldeacao: Baldeacao | None = None                            # opcional: "+ fazer baldeação" (o destino vira o ponto da troca)
    avisar: bool = True                                           # aviso por e-mail (app/agenda.py)
    avisos_min: list[int] = Field(default_factory=lambda: list(MARCOS_PADRAO), max_length=5)   # "saia em 5 min", "saia em 3 min"

    @field_validator("nome")
    @classmethod
    def _nome(cls, v):
        v = " ".join(v.split())
        if len(v) < 2 or any(c in v for c in "<>{}"): raise ValueError("nome do trajeto inválido")
        return v

    @field_validator("linha")
    @classmethod
    def _linha(cls, v):
        if v is not None and not ID.match(v): raise ValueError("linha inválida")
        return v

    @field_validator("dias")
    @classmethod
    def _dias(cls, v): return [d for d in DIA if d in v]   # sem repetição, na ordem da semana

    @field_validator("avisos_min")
    @classmethod
    def _marcos(cls, v):
        if any(m < 0 or m > 60 for m in v): raise ValueError("cada aviso vai de 0 a 60 minutos")
        return sorted(set(v), reverse=True)


class Rotinas(BaseModel):
    rotinas: list[Rotina] = Field(max_length=10)


class Consentimento(BaseModel):
    aceito: Literal[True]


def _contas(request: Request):
    contas = getattr(request.app.state, "contas", None)
    if contas is None: raise HTTPException(503, "Contas não configuradas no servidor.")
    return contas


def _publico(linha): return {k: linha[k] for k in ("consentido_em", "preferencias", "rotinas", "atualizado_em") if k in linha}


@router.get("")
def minha_conta(request: Request, user_id: str = Depends(cidadao)):
    linha = _contas(request).ler(user_id)
    if linha is None: raise HTTPException(404, "Conta sem consentimento ainda. Aceite os termos para salvar dados.")
    return _publico(linha)


@router.post("/consentimento")
def consentir(request: Request, corpo: Consentimento, user_id: str = Depends(cidadao)):
    """Consentimento explícito (LGPD) antes de guardar preferências e rotina."""
    from app.conta import _agora
    contas = _contas(request)
    linha = contas.ler(user_id) or {}
    return _publico(contas.salvar(user_id, consentido_em=linha.get("consentido_em") or _agora()))


def _exige_consentimento(contas, user_id):
    if (contas.ler(user_id) or {}).get("consentido_em") is None:
        raise HTTPException(403, "Aceite os termos antes de salvar dados na conta.")


@router.put("/preferencias")
def salvar_preferencias(request: Request, corpo: Preferencias, user_id: str = Depends(cidadao)):
    contas = _contas(request); _exige_consentimento(contas, user_id)
    if any(not ID.match(x) for x in corpo.evitar_linhas): raise HTTPException(422, "Linha inválida.")
    return _publico(contas.salvar(user_id, preferencias=corpo.model_dump()))


@router.put("/rotinas")
def salvar_rotinas(request: Request, corpo: Rotinas, user_id: str = Depends(cidadao)):
    """Substitui a lista de rotinas (até 10)."""
    contas = _contas(request); _exige_consentimento(contas, user_id)
    return _publico(contas.salvar(user_id, rotinas=[r.model_dump() for r in corpo.rotinas]))


@router.delete("")
def apagar_conta(request: Request, user_id: str = Depends(cidadao)):
    """Apaga preferências, rotina e o login. Sem volta."""
    _contas(request).apagar(user_id)
    return {"apagada": True}


def _modo(request: Request, modo):
    nome = modo or request.app.state.padrao
    if nome not in request.app.state.modos: raise HTTPException(404, f"Modo {nome} não está ligado.")
    return nome, *request.app.state.modos[nome]


@router.get("/agora")
def quando_sair(request: Request, modo: Literal["aovivo", "replay"] | None = None, user_id: str = Depends(cidadao)):
    """Para cada rotina: o primeiro ônibus que dá para pegar no ponto de origem e em quantos minutos sair de casa, com
    frase para ler em voz alta. Usa a previsão do Nível 1 no modo pedido (horário real no ao vivo, simulado no replay)."""
    import datetime as dt
    from app.agenda import DIA, RIO
    from app.previsao.modelo import iso
    linha = _contas(request).ler(user_id)
    if linha is None: raise HTTPException(404, "Conta sem consentimento ainda.")
    nome, p, relogio = _modo(request, modo)
    T, cache = relogio.agora(), {}
    return {"modo": nome, "agora": iso(T), "hoje": DIA[dt.datetime.fromtimestamp(T, RIO).weekday()], "avisos_por_email": email_configurado(),
            "rotinas": [analisar(p, r, T, cache, getattr(request.app.state, "registro", None)) for r in linha.get("rotinas", [])]}


_testes: dict[str, list[float]] = {}   # conta -> horários dos e-mails de teste (no máximo 3 a cada 10 min)


@router.post("/rotinas/{indice}/teste")
def testar_aviso(request: Request, indice: int, modo: Literal["aovivo", "replay"] | None = None, user_id: str = Depends(cidadao)):
    """Manda agora, para o e-mail do login, o aviso que esta rotina mandaria (para a pessoa ver como chega)."""
    import time
    contas = _contas(request); linha = contas.ler(user_id)
    if linha is None: raise HTTPException(404, "Conta sem consentimento ainda.")
    rotinas = linha.get("rotinas", [])
    if not 0 <= indice < len(rotinas): raise HTTPException(404, "Rotina não encontrada. Salve a agenda antes de testar.")
    if not email_configurado(): raise HTTPException(503, "O envio de e-mail ainda não está configurado no servidor.")
    agora = time.monotonic()
    recentes = [t for t in _testes.get(user_id, []) if agora - t < 600]
    if len(recentes) >= 3: raise HTTPException(429, "Você já testou 3 vezes. Espere uns minutos.")
    email = contas.email(user_id)
    if not email: raise HTTPException(503, "Não foi possível ler o e-mail da sua conta agora.")
    nome, p, relogio = _modo(request, modo)
    r = rotinas[indice]
    info = analisar(p, r, relogio.agora(), {}, getattr(request.app.state, "registro", None))
    assunto, texto = (texto_do_problema(info, r) if info["problemas"] else texto_do_aviso(info, r) if info["sair_em_min"] is not None
                      else (f"Teste: {r['nome']}", info["frase"]))
    try: enviar_email(email, "[Teste] " + assunto, texto + ("\n\n(Previsão do replay, com horário simulado.)" if nome == "replay" else ""),
                     cartao=cartao_do_email(info, r))
    except RuntimeError as e: raise HTTPException(503, str(e))
    _testes[user_id] = recentes + [agora]
    return {"enviado": True, "frase": info["frase"]}
