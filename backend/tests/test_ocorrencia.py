from app.ocorrencia import interpretar, texto_ao_passageiro
from app.routes.previsao import status_do_onibus


def test_regras_sem_ia_enguicado_recomenda_evitar():
    x = interpretar("ônibus enguiçado, motor quebrou", "483", {}, usar_ia=False)
    assert x["categoria"] == "problema mecânico no ônibus" and x["recomendacao"] == "evitar_rota" and x["interpretado_por"] == "regras-motivo-v1"


def test_transito_usa_o_medido_como_piso():
    med = {"transito_vezes_o_normal": 1.8, "minutos_a_mais_medidos": 32, "viagem_tipica_min": 40}
    x = interpretar("engarrafamento na Av. Brasil", "483", med, usar_ia=False)
    assert x["categoria"] == "trânsito intenso" and x["minutos"] == 32 and "1,8 vezes" in x["justificativa"]


def test_texto_e_status_evitar():
    x = {"categoria": "acidente", "minutos": 20, "recomendacao": "evitar_rota"}
    assert texto_ao_passageiro("371", "batida", x) == "Linha 371: acidente (motivo informado pela operação: “batida”). Deve atrasar cerca de 20 min; evite esta rota se puder."
    caos = [{"servico": "371", "aviso": "a", "categoria": "trânsito intenso", "motivo": "m", "impacto_min": 5, "recomendacao": "seguir"},
            {"servico": "371", "aviso": "b", "categoria": "acidente", "motivo": "batida", "impacto_min": 20, "recomendacao": "evitar_rota"}]
    s = status_do_onibus({}, {}, "B1", "371", 0, caos)
    assert s["codigo"] == "evitar" and "batida" in s["texto"]


def test_saiu_tarde_quando_a_espera_passa_do_intervalo():
    s = status_do_onibus({}, {}, "B1", "371", 0, (), espera_min=25, intervalo_min=10)
    assert s["codigo"] == "saiu_tarde" and "~25 min" in s["texto"] and "~10 min" in s["texto"]
    assert status_do_onibus({}, {}, "B1", "371", 0, (), espera_min=12, intervalo_min=10)["codigo"] == "no_horario"


def test_atraso_do_operador_soma_nos_minutos_e_reordena():
    from types import SimpleNamespace
    from app.routes.previsao import _com_status
    caso = {"tipo": "ocorrencia", "servico": "371", "aviso": "a", "categoria": "acidente", "motivo": "batida", "impacto_min": 20,
            "recomendacao": "evitar_rota", "expira_em": 9e12}
    state = SimpleNamespace(ocorrencias_aovivo=[caso], registro=None)
    req = SimpleNamespace(app=SimpleNamespace(state=state))
    def rota(serv, total):
        o = {"id_veiculo": "B", "chega_embarque": "2026-01-03T14:05:00Z", "chega_destino": "2026-01-03T14:30:00Z", "minutos_ate_embarque": 5.0, "minutos_total": total}
        return {"servico": serv, "minutos_total": total, "onibus": [o], "pernas": [{"servico": serv, "onibus": [o]}]}
    lista = _com_status(req, [rota("371", 30), rota("100", 40)], 0, "aovivo")
    assert [r["servico"] for r in lista] == ["100", "371"]
    r = lista[1]
    assert r["minutos_total"] == 50 and r["pernas"][0]["onibus"][0]["chega_embarque"] == "2026-01-03T14:25:00Z"
    assert r["pernas"][0]["onibus"][0]["status"]["codigo"] == "evitar"
    assert lista[0]["minutos_total"] == 40                                                   # outra linha não muda
