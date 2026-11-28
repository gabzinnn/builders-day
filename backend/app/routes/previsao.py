"""Rotas públicas de previsão de chegada (Nível 1). Só validam e respondem; a conta está em app/previsao."""
import datetime as dt
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from app.guards import rate_limit
from app.previsao.modelo import iso

router = APIRouter(prefix="/previsao", tags=["previsão"], dependencies=[Depends(rate_limit)])
ID = dict(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_\-]+$")


def instante(request: Request, feita_em: str | None):
    """feita_em informado, ou o horário simulado do replay. Sempre UTC."""
    replay = request.app.state.replay
    if feita_em is None: return replay.agora()
    try: t = dt.datetime.fromisoformat(feita_em.replace("Z", "+00:00"))
    except ValueError: raise HTTPException(422, "feita_em deve ser ISO 8601 em UTC, ex.: 2026-01-03T14:10:00Z")
    if t.tzinfo is None: raise HTTPException(422, "feita_em precisa de fuso (use Z para UTC)")
    return t.timestamp()


@router.get("")
def previsao(request: Request, id_veiculo: str = Query(**ID), stop_id: str = Query(**ID), feita_em: str | None = None):
    """Quando o veículo chega ao ponto."""
    T = instante(request, feita_em)
    t = request.app.state.previsor.preve(id_veiculo, stop_id, T)
    if t is None: raise HTTPException(404, "Sem previsão: veículo sem posição recente no traçado, ou o ponto não está à frente dele.")
    return {"feita_em": iso(T), "id_veiculo": id_veiculo, "stop_id": stop_id, "chegada_prevista": iso(t), "minutos": round((t - T) / 60, 1)}


@router.get("/ponto")
def proximos(request: Request, stop_id: str = Query(**ID), feita_em: str | None = None, limite: int = Query(10, ge=1, le=30)):
    """Próximos veículos a chegar no ponto, em ordem de chegada (horizonte de 30 min)."""
    T = instante(request, feita_em)
    p = request.app.state.previsor
    chegadas = p.proximos(stop_id, T)[:limite]
    def com_posicao(v):
        pos = p.posicao_gps(v, T)
        return {"lat": pos[0], "lng": pos[1]} if pos else {}   # para o mapa; campos opcionais
    return {"feita_em": iso(T), "stop_id": stop_id, "fonte": "SMTR, Prefeitura do Rio de Janeiro",
            "chegadas": [{"id_veiculo": v, "servico": serv, "chegada_prevista": iso(t), "minutos": round((t - T) / 60, 1), **com_posicao(v)}
                         for t, v, serv in chegadas]}


@router.get("/linhas")
def linhas(request: Request):
    """Linhas com ônibus no replay, e uma sugestão de ponto com ônibus chegando para a tela abrir."""
    p = request.app.state.previsor
    return {"linhas": p.linhas_ativas(), "sugestao": p.sugestao(request.app.state.replay.agora())}


@router.get("/linhas/{servico}")
def pontos_da_linha(request: Request, servico: str = Path(**ID)):
    """Sentidos da linha e os pontos de cada um, na ordem do trajeto."""
    sentidos = request.app.state.previsor.pontos_da_linha(servico)
    if not sentidos: raise HTTPException(404, "Linha não encontrada.")
    return {"servico": servico, "sentidos": sentidos}
