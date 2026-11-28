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
