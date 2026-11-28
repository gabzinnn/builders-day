"""Viagem que não saiu: o GTFS programa um ônibus a cada 10 min no traçado reto de 3 km (o mesmo de
test_eventos.py), e o GPS mostra quantos saíram de fato. Tolerância de 15 min depois da saída esperada."""
import numpy as np

from app.eventos.passagens import Passagens
from app.eventos.regras import Detector, carrega_frequencias
from tests.test_eventos import LAT, PONTOS, SHAPES, lon, viagem

A_CADA_10_MIN = {d: {"S1": [[0, 2 * 86400, 600]]} for d in "SUD"}   # vale o dia todo, em qualquer dia


def detector(gps, frequencias=A_CADA_10_MIN, shapes=SHAPES, pontos=PONTOS):
    return Detector(Passagens(shapes, pontos, gps, {v: "371" for v in gps}), frequencias=frequencias)


def nao_saiu(det): return [e for e in det.eventos.values() if e.tipo == "viagem_nao_realizada"]


def parado_no_inicio(desde, ate):
    return [(t, LAT, lon(0), "S1", t) for t in range(desde, ate, 10)]


def test_alerta_quando_a_viagem_programada_nao_sai():
    det = detector({"V1": viagem(1000), "V2": viagem(1600)})   # saíram 2, depois nenhum
    for T in range(1000, 3100, 30): det.avancar(T)              # esperada ~2200 + 15 min = ~3100: ainda não
    assert not nao_saiu(det)
    for T in range(3100, 3400, 30): det.avancar(T)
    [ev] = nao_saiu(det)
    assert ev.servico == "371" and ev.stop_id == "P0" and ev.modelo_detector == "regra-nao-saiu-v1"
    assert ev.confianca == 0.55                                  # uma viagem só: abaixo do corte da triagem
    assert "V2" in ev.evidencia and "frequencies.txt" in ev.evidencia and ev.id_veiculo == ""


def test_segunda_viagem_perdida_sobe_a_confianca_sem_novo_evento():
    no_fim = [(t, LAT, lon(2900), "S1", t) for t in range(1000, 4200, 10)]   # a linha segue com GPS (no fim do traçado)
    det = detector({"V1": viagem(1000), "V2": viagem(1600), "V9": no_fim})
    for T in range(1000, 4100, 30): det.avancar(T)               # ~10 min depois: a segunda também não saiu
    [ev] = nao_saiu(det)
    assert ev.confianca == 0.7


def test_onibus_parado_no_inicio_e_atraso_nao_viagem_perdida():
    det = detector({"V1": viagem(1000), "V2": viagem(1600), "V3": parado_no_inicio(2000, 3500)})
    for T in range(1000, 3400, 30): det.avancar(T)
    assert not nao_saiu(det)


def test_sem_programacao_a_regra_fica_desligada():
    det = detector({"V1": viagem(1000), "V2": viagem(1600)}, frequencias={})
    for T in range(1000, 4000, 30): det.avancar(T)
    assert not nao_saiu(det)
    assert carrega_frequencias("/nao/existe.json") == {}


def test_nunca_visto_saindo_nao_alerta():
    """Sem nenhuma saída no GPS pode ser só falta de GPS no começo do traçado: não acusamos."""
    det = detector({"V1": [(t, LAT, lon(2900), "S1", t) for t in range(1000, 4000, 10)]})
    for T in range(1000, 4000, 30): det.avancar(T)
    assert not nao_saiu(det)


def test_no_maximo_um_alerta_por_linha_por_hora():
    shapes = {"S1": SHAPES["S1"], "S2": SHAPES["S1"]}
    pontos = {"S1": PONTOS["S1"], "S2": PONTOS["S1"]}
    freq = {d: {"S1": [[0, 2 * 86400, 600]], "S2": [[0, 2 * 86400, 600]]} for d in "SUD"}
    gps = {"V1": viagem(1600), "V2": [(t, la, lo, "S2", m) for t, la, lo, _, m in viagem(1600)]}
    det = detector(gps, frequencias=freq, shapes=shapes, pontos=pontos)
    for T in range(1000, 3400, 30): det.avancar(T)
    assert len(nao_saiu(det)) == 1


def test_frequencias_versionadas_tem_sabado():
    freq = carrega_frequencias()
    assert {"S", "U", "D"} <= set(freq) and all(hw > 0 for f in freq["S"].values() for _, _, hw in f)
    assert np.mean([len(f) for f in freq["S"].values()]) >= 1
