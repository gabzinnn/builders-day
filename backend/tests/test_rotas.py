"""Planejador de rotas diretas: traçado reto de 3 km, pontos a cada 1 km, trecho típico de 120 s (como em test_previsao)."""
import numpy as np
from app.previsao.modelo import Previsor, coordenada_no_shape, treina, ts, xy
from app.previsao.rotas import paradas_perto, planejar

lat = np.full(31, -22.9); lon = -43.2 + np.linspace(0, 3000, 31) / 102500
x, y = xy(lat, lon); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
pts = [(f"P{i}", float(np.interp(1000 * i, d, d))) for i in range(4)]
gtfs = {"S1": ((x, y, d), pts)}
catalogo = {"nomes": {f"P{i}": f"Ponto {i}" for i in range(4)}, "linhas": {"371": {"S1": "Fim"}}}


def previsor():
    perfis = treina(gtfs, {("V0", "S1"): [(1000 + 120 * i, f"P{i}") for i in range(4)]})
    p = Previsor({"shapes": {"S1": gtfs["S1"][0]}, "pontos": {"S1": pts}, "perfis": perfis, "catalogo": catalogo})
    lon_v = lambda m: -43.2 + m / 102500
    p.gps["V1"] = [(1990, -22.9, lon_v(400), "S1", 1980), (2000, -22.9, lon_v(500), "S1", 1980)]   # a ~500 m do início
    p.servico["V1"] = "371"
    return p


def perto(m_ao_longo, norte_m=0):
    la, lo = coordenada_no_shape(gtfs["S1"][0], m_ao_longo)
    return la + norte_m / 110540, lo


def test_paradas_perto_ordena_por_distancia():
    p = previsor()
    assert [s for s, _ in paradas_perto(p, *perto(1300), raio=1400)] == ["P1", "P2", "P0"]
    assert paradas_perto(p, *perto(1500), raio=100) == []


def test_rota_direta_com_onibus_chegando():
    p = previsor()
    rotas = planejar(p, perto(1000, 50), perto(3000, 100), 2030)
    assert len(rotas) == 1
    r = rotas[0]
    assert (r["servico"], r["destino"]) == ("371", "Fim")
    assert (r["embarque"]["stop_id"], r["desembarque"]["stop_id"]) == ("P1", "P3")
    assert 45 <= r["embarque"]["metros"] <= 55 and 95 <= r["desembarque"]["metros"] <= 105
    o = r["onibus"][0]
    assert o["id_veiculo"] == "V1" and abs(ts(o["chega_embarque"]) - 2060) < 2 and o["chega_destino"].endswith("Z") and abs(o["minutos_no_onibus"] - 4) < 0.1
    assert r["trecho"][0] != r["trecho"][-1] and len(r["trecho"]) >= 2
    assert abs(o["minutos_total"] - (o["minutos_ate_embarque"] + o["minutos_no_onibus"] + 100 / 1.2 / 60)) < 0.2


def test_sem_rota_quando_o_sentido_nao_serve():
    p = previsor()
    assert planejar(p, perto(3000), perto(1000), 2030) == []                    # destino ficou para trás
    assert planejar(p, perto(1000, 5000), perto(3000), 2030) == []             # origem longe de qualquer ponto
    assert planejar(p, perto(1000), perto(3000), 2030 + 301 + 30) == []        # ônibus sem posição recente
    assert planejar(p, perto(0), perto(3000), 2030) == []                      # o ônibus já passou do P0 e não há outro
