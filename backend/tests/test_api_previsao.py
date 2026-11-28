"""Rotas HTTP da previsão (/previsao/*): validação de entrada e formato das respostas.

Usa um modelo sintético (traçado reto de 3 km, pontos P0..P3 a cada 1 km, 120 s por trecho)
e um relógio fixo em T = 2030 s. Sem rede, sem GPS real.
"""
from types import SimpleNamespace as NS

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import guards
from app.previsao.modelo import Previsor, treina, xy
from app.routes import previsao as rotas_previsao

T = 2030


@pytest.fixture
def cliente():
    lat = np.full(31, -22.9); lon = -43.2 + np.linspace(0, 3000, 31) / 102500
    x, y = xy(lat, lon); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    pts = [(f"P{i}", float(np.interp(1000 * i, d, d))) for i in range(4)]
    gtfs = {"S1": ((x, y, d), pts)}
    chegadas = {("V0", "S1"): [(1000 + 120 * i, f"P{i}") for i in range(4)]}
    p = Previsor({"shapes": {"S1": gtfs["S1"][0]}, "pontos": {"S1": pts}, "perfis": treina(gtfs, chegadas),
                  "catalogo": {"nomes": {"P2": "Ponto Dois"}, "linhas": {"L1": {"S1": "Fim"}}}})
    lon_v = lambda m: -43.2 + m / 102500
    p.gps["V1"] = [(1990, -22.9, lon_v(400), "S1", 1980), (2000, -22.9, lon_v(500), "S1", 1980)]
    p.servico["V1"] = "L1"

    api = FastAPI(); api.include_router(rotas_previsao.router)
    api.state.modos = {"replay": (p, NS(agora=lambda: T))}; api.state.padrao = "replay"
    guards._acessos.clear(); rotas_previsao._feed.clear()
    return TestClient(api)


def test_previsao_de_um_onibus_num_ponto(cliente):
    """V1 estava a 500 m às 2000 s; até P2 (2 km) faltam meio trecho + um trecho = 180 s.
    Chega por volta de 2180 s, ou seja, 2,5 min depois de T = 2030 s."""
    r = cliente.get("/previsao", params={"id_veiculo": "V1", "stop_id": "P2"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["modo"] == "replay" and corpo["feita_em"].endswith("Z")
    assert corpo["minutos"] == pytest.approx(2.5, abs=0.1)


def test_ponto_que_ja_ficou_para_tras_responde_404(cliente):
    assert cliente.get("/previsao", params={"id_veiculo": "V1", "stop_id": "P0"}).status_code == 404


def test_feita_em_sem_fuso_e_recusado(cliente):
    """Horário ambíguo não entra: exigimos UTC com Z (formato da entrega)."""
    r = cliente.get("/previsao", params={"id_veiculo": "V1", "stop_id": "P2", "feita_em": "2026-01-03T14:10:00"})
    assert r.status_code == 422


def test_id_com_caractere_estranho_e_recusado(cliente):
    """Os ids só aceitam letras, números, _ e -: nada de injeção na URL."""
    assert cliente.get("/previsao", params={"id_veiculo": "V1;drop", "stop_id": "P2"}).status_code == 422


def test_modo_desligado_responde_404(cliente):
    assert cliente.get("/previsao/ponto", params={"stop_id": "P2", "modo": "aovivo"}).status_code == 404


def test_proximos_do_ponto_trazem_linha_e_posicao_para_o_mapa(cliente):
    chegadas = cliente.get("/previsao/ponto", params={"stop_id": "P2"}).json()["chegadas"]
    assert [c["id_veiculo"] for c in chegadas] == ["V1"]
    assert chegadas[0]["servico"] == "L1" and {"lat", "lng"} <= chegadas[0].keys()


def test_feed_trip_updates_em_json_avisa_que_e_simulado(cliente):
    """No replay o feed diz `simulado: true`: nada de resultado de replay fingindo ser ao vivo."""
    corpo = cliente.get("/previsao/gtfs-rt/trip-updates", params={"formato": "json"}).json()
    assert corpo["simulado"] is True
    assert corpo["viagens"][0]["id_veiculo"] == "V1"


def test_feed_trip_updates_em_protobuf(cliente):
    r = cliente.get("/previsao/gtfs-rt/trip-updates")
    assert r.status_code == 200 and r.headers["content-type"] == "application/x-protobuf"


def test_coordenada_fora_do_rio_e_recusada(cliente):
    assert cliente.get("/previsao/pontos-proximos", params={"lat": 0, "lng": 0}).status_code == 422
