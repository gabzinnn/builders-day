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


# ---- baldeação: duas linhas que se cruzam num ponto (X) --------------------------------------------------------
def modelo_com_cruzamento():
    """S1 anda para o leste (lat fixa), S2 anda para o norte; as duas passam pelo ponto X a 1500 m do início de cada uma."""
    n = 31
    lat1, lon1 = np.full(n, -22.9), -43.2 + np.linspace(0, 3000, n) / 102500
    lat2, lon2 = -22.9 - 1500 / 110540 + np.linspace(0, 3000, n) / 110540, np.full(n, -43.2 + 1500 / 102500)
    shp = {}
    for s, (la, lo) in {"S1": (lat1, lon1), "S2": (lat2, lon2)}.items():
        x, y = xy(la, lo); d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        shp[s] = (x, y, d)
    at = lambda s, m: float(np.interp(m, shp[s][2], shp[s][2]))
    pontos = {"S1": [("A0", at("S1", 500)), ("X", at("S1", 1500)), ("A3", at("S1", 3000))],
              "S2": [("B0", at("S2", 0)), ("X", at("S2", 1500)), ("B3", at("S2", 3000))]}
    chegadas = {("V0", s): [(1000 + (180 if s == "S1" else 300) * i, sid) for i, (sid, _) in enumerate(pts)] for s, pts in pontos.items()}   # a 200 é mais lenta: chega ao cruzamento ~2 min depois da 100
    perfis = treina({s: (shp[s], pontos[s]) for s in shp}, chegadas)
    cat = {"nomes": {"A0": "Início A", "X": "Cruzamento", "A3": "Fim A", "B0": "Início B", "B3": "Fim B"},
           "linhas": {"100": {"S1": "Fim A"}, "200": {"S2": "Fim B"}}}
    p = Previsor({"shapes": shp, "pontos": pontos, "perfis": perfis, "catalogo": cat})
    # ônibus da 100 a 200 m do início (o ponto A0 fica a 500 m); ônibus da 200 a 100 m do início (X fica a 1500 m): chega ao cruzamento logo depois do da 100
    def registros(s, m, lat0, lon0):
        la, lo = coordenada_no_shape(shp[s], m); return [(1990, la, lo, s, 1980), (2000, la, lo, s, 1980)]
    p.gps["V100"], p.servico["V100"] = registros("S1", 200, 0, 0), "100"
    p.gps["V200"], p.servico["V200"] = registros("S2", 100, 0, 0), "200"
    return p, shp


def test_baldeacao_conecta_duas_linhas_no_cruzamento():
    from app.previsao.baldeacao import planejar_com_troca
    p, shp = modelo_com_cruzamento()
    origem, destino = coordenada_no_shape(shp["S1"], 500), coordenada_no_shape(shp["S2"], 3000)
    assert planejar(p, origem, destino, 2030) == []                                 # nenhuma linha leva direto
    rotas = planejar_com_troca(p, origem, destino, 2030)
    assert len(rotas) == 1
    r = rotas[0]
    assert r["trocas"] == 1 and r["servico"] == "100 + 200"
    a, b = r["pernas"]
    assert (a["servico"], a["embarque"]["stop_id"], a["desembarque"]["stop_id"]) == ("100", "A0", "X")
    assert (b["servico"], b["embarque"]["stop_id"], b["desembarque"]["stop_id"]) == ("200", "X", "B3")
    assert r["troca"]["metros"] == 0 and 1 <= r["troca"]["espera_min"] < 3   # espera conta da chegada real; a folga de 1 min fica de fora
    # o segundo ônibus só vale se chegar ao cruzamento depois do primeiro
    assert ts(b["onibus"][0]["chega_embarque"]) >= ts(a["onibus"][0]["chega_destino"]) - 20
    assert r["minutos_total"] == round((ts(b["onibus"][0]["chega_destino"]) - 2030) / 60, 1)
    assert len(r["trecho"]) >= 4 and r["caminhada_m"] < 5


def test_baldeacao_nao_inventa_rota_sem_segundo_onibus():
    from app.previsao.baldeacao import planejar_com_troca
    p, shp = modelo_com_cruzamento()
    del p.gps["V200"]                                                                # sem ônibus da 200 no ar
    assert planejar_com_troca(p, coordenada_no_shape(shp["S1"], 500), coordenada_no_shape(shp["S2"], 3000), 2030) == []


def test_baldeacao_recusa_segundo_onibus_que_ja_passou_pelo_cruzamento():
    from app.previsao.baldeacao import planejar_com_troca
    p, shp = modelo_com_cruzamento()
    la, lo = coordenada_no_shape(shp["S2"], 1000)                                    # o da 200 já está perto do cruzamento
    p.gps["V200"] = [(1990, la, lo, "S2", 1980), (2000, la, lo, "S2", 1980)]
    assert planejar_com_troca(p, coordenada_no_shape(shp["S1"], 500), coordenada_no_shape(shp["S2"], 3000), 2030) == []   # chegaria antes


def test_perna_sem_onibus_visivel_sai_pela_frequencia():
    """Os dois ônibus da 200 já passaram do cruzamento: a segunda perna sai pela frequência (estimada), não some."""
    from app.previsao.planejador import planejar_rotas
    p, shp = modelo_com_cruzamento()
    for v, m in (("V200", 2000), ("V201", 2600)):
        la, lo = coordenada_no_shape(shp["S2"], m)
        p.gps[v], p.servico[v] = [(1990, la, lo, "S2", 1980), (2000, la, lo, "S2", 1980)], "200"
    rotas = planejar_rotas(p, coordenada_no_shape(shp["S1"], 500), coordenada_no_shape(shp["S2"], 3000), 2030)
    assert len(rotas) == 1 and rotas[0]["servico"] == "100 + 200"
    a, b = rotas[0]["pernas"]
    assert a["onibus"][0]["id_veiculo"] == "V100" and not a["onibus"][0].get("estimado")
    o = b["onibus"][0]
    assert o["estimado"] and o["id_veiculo"] == "" and ts(o["chega_embarque"]) > ts(a["onibus"][0]["chega_destino"])
    assert "a cada" in rotas[0]["explicacao"] and "100" in rotas[0]["explicacao"]


def test_planejador_diz_a_rota_em_texto_e_respeita_sem_troca():
    from app.previsao.planejador import planejar_rotas
    p, shp = modelo_com_cruzamento()
    origem, destino = coordenada_no_shape(shp["S1"], 500), coordenada_no_shape(shp["S2"], 3000)
    assert planejar_rotas(p, origem, destino, 2030, max_trocas=0) == []
    r = planejar_rotas(p, origem, destino, 2030)[0]
    assert r["explicacao"].startswith("Ande") and "pelo GPS" in r["explicacao"]


# ---- linhas que aproximam do destino (sem rota porta a porta) ------------------------------------------------
def test_linhas_perto_sugere_a_linha_que_chega_mais_perto():
    from app.previsao.aproximacao import linhas_perto
    p = previsor()
    # destino a 1,2 km ao norte do P3: longe demais para o planejador (800 m), mas a 371 ainda é o que mais aproxima
    lista = linhas_perto(p, perto(1000, 50), perto(3000, 1200), 2030)
    assert [x["servico"] for x in lista] == ["371"]
    x = lista[0]
    assert (x["embarque"]["stop_id"], x["desembarque"]["stop_id"]) == ("P1", "P3")
    # 1,2 km de qualquer rua com ônibus: a caminhada cai na linha reta com 30% a mais (app/previsao/a_pe.py)
    assert 1500 <= x["desembarque"]["metros"] <= 1620 and abs(x["desembarque"]["minutos_a_pe"] - x["desembarque"]["metros"] / 1.2 / 60) < 0.1
    assert x["onibus_no_ar"] == 1 and abs(x["minutos_no_onibus"] - 4) < 0.1


def test_linhas_perto_ignora_sentido_que_afasta():
    from app.previsao.aproximacao import linhas_perto
    p = previsor()
    assert linhas_perto(p, perto(3000, 50), perto(0, 50), 2030) == []   # o traçado só vai para o leste


def test_caminhada_vai_pela_rua_e_nao_corta_caminho():
    from app.previsao.a_pe import paradas_a_pe
    p = previsor()
    # 50 m ao norte do P1: até o P1 são 50 m; até o P0 é preciso andar 1 km pela rua (a linha reta daria quase o mesmo)
    a = dict(paradas_a_pe(p, *perto(1000, 50), 1500))
    assert 45 <= a["P1"] <= 60 and 990 <= a["P0"] <= 1080 and "P3" not in a


def test_troca_apertada_demais_nao_vale(monkeypatch):
    """A 200 chega ao cruzamento ~2 min depois da 100: com folga de 3 min na troca, a rota não existe; com 1 min, existe."""
    from app.previsao.planejador import planejar_rotas
    p, shp = modelo_com_cruzamento()
    o, d = coordenada_no_shape(shp["S1"], 500), coordenada_no_shape(shp["S2"], 3000)
    assert len(planejar_rotas(p, o, d, 2030)) == 1
    monkeypatch.setattr("app.previsao.planejador.FOLGA_TROCA_S", 180)
    assert planejar_rotas(p, o, d, 2030) == []
