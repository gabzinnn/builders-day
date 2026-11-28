"""Teste mínimo do modelo: traçado reto de 3 km, pontos a cada 1 km, trecho típico de 120 s."""
import pickle, tempfile
import numpy as np
from app.previsao.modelo import Previsor, treina, xy, iso

lat = np.full(31, -22.9); lon = -43.2 + np.linspace(0, 3000, 31) / 102500   # ~1 m por passo de 1/102500 grau nesta latitude
x, y = xy(lat, lon); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
pts = [(f"P{i}", float(np.interp(1000 * i, d, d))) for i in range(4)]
gtfs = {"S1": ((x, y, d), pts)}
chegadas = {("V0", "S1"): [(1000 + 120 * i, f"P{i}") for i in range(4)]}


def test_preve_pelo_tempo_tipico():
    perfis = treina(gtfs, chegadas)
    assert np.allclose(perfis["S1"][1], [0, 120, 240, 360])
    with tempfile.NamedTemporaryFile(suffix=".pkl") as f:
        pickle.dump({"shapes": {"S1": gtfs["S1"][0]}, "pontos": {"S1": pts}, "perfis": perfis}, open(f.name, "wb"))
        p = Previsor(f.name)
    lon_v = lambda m: -43.2 + m / 102500
    # veículo em 500 m (metade do trecho P0→P1) às 2000 s; registro recebido no minuto 1980
    p.gps["V1"] = [(1990, -22.9, lon_v(400), "S1", 1980), (2000, -22.9, lon_v(500), "S1", 1980)]
    t = p.preve("V1", "P2", 2030)
    assert abs(t - (2000 + 60 + 120)) < 2, iso(t)
    assert p.preve("V1", "P0", 2030) is None            # ponto já ficou para trás
    # em T=2000 o registro de 2000 ainda não vale (datetime < feita_em): usa o de 1990, em 400 m
    assert abs(p.preve("V1", "P2", 2000) - (1990 + 72 + 120)) < 2
    assert p.preve("V1", "P2", 2000 + 301 + 30) is None # posição velha demais (> 5 min)
    assert [v for _, v, _ in p.proximos("P2", 2030)] == ["V1"]
