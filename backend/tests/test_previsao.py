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


def test_coordenadas_para_o_mapa():
    from app.previsao.modelo import coordenada_no_shape, latlon, trajeto_do_shape
    la, lo = latlon(*xy(-22.95, -43.18))
    assert abs(float(la) + 22.95) < 1e-9 and abs(float(lo) + 43.18) < 1e-9           # inversa de xy()
    la10, lo10 = coordenada_no_shape(gtfs["S1"][0], d[10])                              # o 11º vértice do traçado
    assert abs(la10 + 22.9) < 1e-6 and abs(lo10 - lon[10]) < 1e-6
    traj = trajeto_do_shape(gtfs["S1"][0], passo=500)
    assert traj[0] == [-22.9, -43.2] and abs(traj[-1][1] - lon[-1]) < 1e-6 and len(traj) < 10

    p = Previsor({"shapes": {"S1": gtfs["S1"][0]}, "pontos": {"S1": pts}, "perfis": treina(gtfs, chegadas),
                  "catalogo": {"nomes": {"P0": "Início", "P1": "Meio"}, "linhas": {"371": {"S1": "Fim"}}}})
    sentido = p.pontos_da_linha("371")[0]
    assert sentido["destino"] == "Fim" and sentido["trajeto"][0] == [-22.9, -43.2]
    assert [q["nome"] for q in sentido["pontos"][:2]] == ["Início", "Meio"]
    assert all({"lat", "lng"} <= q.keys() for q in sentido["pontos"])
    # posição do ônibus: só vale o registro já recebido (minuto < T) e recente (< 5 min)
    p.gps["V1"] = [(1990, -22.9, -43.19, "S1", 1980), (2000, -22.9, -43.18, "S1", 2010)]
    assert p.posicao_gps("V1", 2030) == (-22.9, -43.18)
    assert p.posicao_gps("V1", 2005) == (-22.9, -43.19)       # o de 2000 só chega no minuto 2010
    assert p.posicao_gps("V1", 2000 + 301 + 30) is None
    assert p.posicao_gps("V9", 2030) is None


def test_ao_vivo_limpa_e_deduz_tracado():
    """Minuto da API: relógio errado sai, registro sem shape_id ganha o traçado da linha se anda para a frente nele."""
    from app.previsao.aovivo import AoVivo
    p = Previsor({"shapes": {"S1": gtfs["S1"][0]}, "pontos": {"S1": pts}, "perfis": treina(gtfs, chegadas),
                  "catalogo": {"nomes": {}, "linhas": {"L1": {"S1": "Fim"}}}})
    vivo = AoVivo(p)
    lon_v = lambda m: -43.2 + m / 102500
    reg = lambda v, seg, m, shape="", serv="L1": {"id_veiculo": v, "servico": serv, "latitude": -22.9, "longitude": lon_v(m),
                                                  "shape_id": shape, "datetime": iso(seg)}
    M = 1_800_000_000 // 60 * 60
    vivo.ingere(M, [reg("V1", M + 10, 400), reg("V1", M + 40, 500),       # sem shape, andando para a frente
                    reg("V2", M + 20, 900), reg("V2", M + 50, 800),       # sem shape, andando para trás: não deduz
                    reg("V3", M - 4000, 100, "S1")])                      # relógio ~1 h atrasado: descartado
    assert [r[3] for r in p.gps["V1"]] == ["S1", "S1"] and [r[3] for r in p.gps["V2"]] == ["", ""]
    assert "V3" not in p.gps and p.servico["V1"] == "L1"
    assert abs(p.preve("V1", "P2", M + 70) - (M + 40 + 60 + 120)) < 2
    vivo.ingere(M + 60, [reg("V1", M + 70, 500)])                         # parado: mantém o traçado de antes
    assert p.gps["V1"][-1][3] == "S1" and len(p.gps["V1"]) == 3
