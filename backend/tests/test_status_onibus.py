from app.previsao.modelo import ts
from app.routes.previsao import status_do_onibus

T = ts("2026-11-28T15:00:00Z")
EV = {
    "a": {"id_evento": "a", "tipo": "atraso", "id_veiculo": "B1", "servico": "371", "detectado_em": "2026-11-28T14:50:00Z", "descricao": "Parece a via."},
    "b": {"id_evento": "b", "tipo": "atraso", "id_veiculo": "B2", "servico": "371", "detectado_em": "2026-11-28T14:55:00Z", "descricao": "Parece o veículo."},
    "c": {"id_evento": "c", "tipo": "atraso", "id_veiculo": "B3", "servico": "474", "detectado_em": "2026-11-28T15:10:00Z", "descricao": "Parece o veículo."},
}


def test_transito_quando_a_via_esta_lenta():
    assert status_do_onibus(EV, {}, "B1", "371", T)["codigo"] == "transito"


def test_possivel_problema_quando_so_o_onibus_esta_lento():
    assert status_do_onibus(EV, {}, "B2", "371", T)["codigo"] == "problema_veiculo"


def test_nao_usa_evento_do_futuro():
    assert status_do_onibus(EV, {}, "B3", "474", T)["codigo"] == "no_horario"


def test_relato_aprovado_da_linha_vem_primeiro():
    assert status_do_onibus(EV, {"b": {"decisao_humana": "aceitou"}}, "B9", "371", T)["codigo"] == "relato"
    assert status_do_onibus(EV, {"b": {"decisao_humana": "rejeitou"}}, "B9", "371", T)["codigo"] == "no_horario"
