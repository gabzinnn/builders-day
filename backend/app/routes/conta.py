"""Conta do passageiro (opcional): consentimento, preferências e rotina. Tudo exige login e o consentimento
explícito vem antes de guardar qualquer dado. A pessoa vê e apaga os próprios dados quando quiser."""
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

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


class Rotina(BaseModel):
    nome: str = Field(min_length=1, max_length=40)                 # "Ida para o trabalho"
    origem: Lugar
    destino: Lugar
    linha: str | None = Field(default=None, max_length=40)       # opcional: a linha que a pessoa costuma pegar
    dias: list[DIAS] = Field(min_length=1, max_length=7)
    hora: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")      # hora do Rio em que quer pegar o ônibus
    minutos_ate_o_ponto: int = Field(default=5, ge=0, le=60)      # caminhada de casa até o ponto
    avisar: bool = True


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


DIA = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
FOLGA_S = 60   # chegar ao ponto 1 min antes do ônibus


@router.get("/agora")
def quando_sair(request: Request, modo: Literal["aovivo", "replay"] | None = None, user_id: str = Depends(cidadao)):
    """Para cada rotina: o próximo ônibus no ponto de origem e em quantos minutos sair de casa, com frase para ler
    em voz alta. Usa a previsão do Nível 1 no modo pedido (horário real no ao vivo, simulado no replay)."""
    import datetime as dt
    from app.previsao.modelo import iso
    from app.previsao.rotas import indice, planejar
    linha = _contas(request).ler(user_id)
    if linha is None: raise HTTPException(404, "Conta sem consentimento ainda.")
    nome = modo or request.app.state.padrao
    if nome not in request.app.state.modos: raise HTTPException(404, f"Modo {nome} não está ligado.")
    p, relogio = request.app.state.modos[nome]
    T = relogio.agora()
    hoje = DIA[dt.datetime.fromtimestamp(T, dt.timezone(dt.timedelta(hours=-3))).weekday()]
    coords, saida = None, []
    for r in linha.get("rotinas", []):
        origem, destino = r["origem"]["stop_id"], r["destino"]["stop_id"]
        if r.get("linha"):
            chegadas = [(t, serv) for t, v, serv in p.proximos(origem, T) if serv == r["linha"]]
        elif (coords := coords or indice(p)["coords"]) and origem in coords and destino in coords:
            rotas = planejar(p, coords[origem], coords[destino], T, limite=3)
            chegadas = sorted((T + rt["onibus"][0]["minutos_ate_embarque"] * 60, rt["servico"]) for rt in rotas)
        else:
            chegadas = []
        item = {"nome": r["nome"], "hoje": hoje in r["dias"], "hora_planejada": r["hora"], "origem": r["origem"]["nome"]}
        anda = r["minutos_ate_o_ponto"] * 60 + FOLGA_S
        da_tempo = [(t, serv) for t, serv in chegadas if t - T >= anda]   # o primeiro que dá para pegar saindo agora
        perdido = next(((t, serv) for t, serv in chegadas if t - T < anda), None)
        if not da_tempo:
            frase = f"{r['nome']}: nenhum ônibus que dê para pegar a tempo agora no ponto {r['origem']['nome']}."
            if perdido: frase = f"{r['nome']}: a {perdido[1]} chega em cerca de {round((perdido[0] - T) / 60)} minutos, mas não dá tempo de chegar ao ponto. Nenhum outro previsto agora."
            item |= {"proximo": None, "frase": frase}
        else:
            t, serv = da_tempo[0]
            chega, sair = round((t - T) / 60), max(0, round((t - T - anda) / 60))
            antes = (f"A {perdido[1]} que chega em {round((perdido[0] - T) / 60)} minutos você não pega. " if perdido and perdido[0] < t else "")
            frase = (f"{r['nome']}: {antes}A {serv} chega no ponto {r['origem']['nome']} em cerca de {chega} minutos. "
                     + (f"Saia em {sair} minutos." if sair > 0 else "Saia agora."))
            item |= {"proximo": {"servico": serv, "chega_em_min": chega, "chegada": iso(t)}, "sair_em_min": sair, "frase": frase,
                     "depois": [{"servico": s, "chega_em_min": round((x - T) / 60)} for x, s in da_tempo[1:3]]}
        saida.append(item)
    return {"modo": nome, "agora": iso(T), "hoje": hoje, "rotinas": saida}
