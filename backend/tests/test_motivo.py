from app.motivo import aviso, categoria, impacto_min
from app.routes.previsao import status_do_onibus


def test_categoria_por_palavra_chave_sem_acento():
    assert categoria("Ônibus QUEBROU no viaduto") == "problema mecânico no ônibus"
    assert categoria("engarrafamento na Linha Amarela") == "trânsito intenso"
    assert categoria("alagamento na Praça da Bandeira") == "chuva ou alagamento"
    assert categoria("xyz") == "ocorrência na operação"


def test_impacto_e_aviso():
    assert impacto_min(600, 3.0) == 20 and impacto_min(600, 1.0) == 1
    t = aviso("483", "batida no cruzamento", "Central", 2, 12)
    assert t.startswith("Linha 483: 2 ônibus saíram de circulação por acidente") and "cerca de 12 min" in t


def test_status_do_onibus_usa_o_motivo_do_caos():
    caos = [{"servico": "483", "aviso": "x", "categoria": "acidente", "motivo": "batida", "impacto_min": 12}]
    s = status_do_onibus({}, {}, "B1", "483", 0, caos)
    assert s["codigo"] == "relato" and "batida" in s["texto"] and "12 min" in s["texto"]
    assert status_do_onibus({}, {}, "B1", "100", 0, caos)["codigo"] == "no_horario"
