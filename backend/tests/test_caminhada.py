"""Trechos a pé desenhados pelas ruas (app/previsao/caminhada.py, D-016). Cliente HTTP falso: sem rede."""
import pytest

from app.previsao import caminhada as c

A, B = (-22.950, -43.164), (-22.939, -43.173)


@pytest.fixture(autouse=True)
def _limpa(monkeypatch):
    c._cache.clear(); c._chamadas.clear()
    monkeypatch.setenv("WALK_ROUTER", "osrm")
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)


def osrm_ok(chamadas):
    def get(url, timeout):
        chamadas.append(url)
        return {"routes": [{"distance": 1830.4, "duration": 1310.2,
                            "geometry": {"coordinates": [[A[1], A[0]], [-43.168, -22.945], [B[1], B[0]]]}}]}
    return get


def test_osrm_devolve_caminho_pelas_ruas_em_lat_lng():
    chamadas = []
    r = c.caminho_a_pe(A, B, get=osrm_ok(chamadas))
    assert r["fonte"] == "osrm" and r["aproximado"] is False
    assert r["coords"][1] == [-22.945, -43.168] and r["metros"] == 1830 and r["segundos"] == 1310
    assert "-43.164000,-22.950000;-43.173000,-22.939000" in chamadas[0]   # OSRM pede lon,lat


def test_cache_evita_segunda_chamada():
    chamadas = []
    c.caminho_a_pe(A, B, get=osrm_ok(chamadas)); c.caminho_a_pe(A, B, get=osrm_ok(chamadas))
    assert len(chamadas) == 1


def test_falha_vira_reta_aproximada_e_nao_entra_no_cache():
    def cai(url, timeout): raise TimeoutError
    r = c.caminho_a_pe(A, B, get=cai)
    assert r["fonte"] == "reta" and r["aproximado"] is True and len(r["coords"]) == 2
    assert not c._cache


def test_limite_por_minuto(monkeypatch):
    monkeypatch.setattr(c, "MAX_CHAMADAS_POR_MIN", 1)
    chamadas = []
    c.caminho_a_pe(A, B, get=osrm_ok(chamadas))
    r = c.caminho_a_pe((-22.96, -43.18), B, get=osrm_ok(chamadas))
    assert len(chamadas) == 1 and r["aproximado"] is True


def test_reta_nao_chama_ninguem(monkeypatch):
    monkeypatch.setenv("WALK_ROUTER", "reta")
    def nao(*a): raise AssertionError("não devia chamar")
    assert c.caminho_a_pe(A, B, get=nao)["aproximado"] is True


def test_google_com_chave_e_mascara(monkeypatch):
    monkeypatch.setenv("WALK_ROUTER", "google"); monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "falsa")
    vistos = {}
    def post(url, corpo, headers, timeout):
        vistos.update(headers); vistos["modo"] = corpo["travelMode"]
        return {"routes": [{"distanceMeters": 900, "duration": "700s", "polyline": {"encodedPolyline": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"}}]}
    r = c.caminho_a_pe(A, B, post=post)
    assert r["fonte"] == "google" and r["segundos"] == 700 and vistos["modo"] == "WALK"
    assert "routes.polyline.encodedPolyline" in vistos["X-Goog-FieldMask"]
    assert r["coords"][0] == [38.5, -120.2] and len(r["coords"]) == 3   # exemplo oficial da polyline


def test_google_sem_chave_usa_osrm(monkeypatch):
    monkeypatch.setenv("WALK_ROUTER", "google")
    assert c.caminho_a_pe(A, B, get=osrm_ok([]))["fonte"] == "osrm"


def parada(sid, lat, lng): return {"stop_id": sid, "lat": lat, "lng": lng}


def test_com_caminhos_so_nas_primeiras_rotas_e_com_troca():
    troca = {"embarque": parada("E", -22.94, -43.17), "desembarque": parada("D2", -22.93, -43.18),
             "pernas": [{"embarque": parada("E", -22.94, -43.17), "desembarque": parada("D1", -22.935, -43.175)},
                        {"embarque": parada("E2", -22.936, -43.176), "desembarque": parada("D2", -22.93, -43.18)}]}
    direta = {"embarque": parada("E", -22.94, -43.17), "desembarque": parada("D", -22.93, -43.18),
              "pernas": [{"embarque": parada("E", -22.94, -43.17), "desembarque": parada("D", -22.93, -43.18)}]}
    rotas = [troca, direta, dict(direta), dict(direta)]
    c.com_caminhos_a_pe(rotas, A, B, get=osrm_ok([]))
    assert set(troca["caminhos_a_pe"]) == {"ate_embarque", "troca_1", "ate_destino"}
    assert set(direta["caminhos_a_pe"]) == {"ate_embarque", "ate_destino"}
    assert "caminhos_a_pe" not in rotas[3]
    assert troca["caminhos_a_pe"]["troca_1"]["fonte"] == "osrm"
