"""Detector de eventos num traçado reto de 3 km com pontos a cada 500 m. Ônibus a 10 m/s, GPS a cada 10 s."""
import numpy as np

from app.eventos.passagens import Passagens
from app.eventos.regras import Detector
from app.previsao.modelo import KX, xy

LAT = -22.9
lon = lambda x: x / KX - 43.2
X, Y = xy(np.full(31, LAT), lon(np.linspace(0, 3000, 31)))
D = np.linspace(0, 3000, 31)
SHAPES = {"S1": (X, Y, D)}
PONTOS = {"S1": [(f"P{i}", 500.0 * i) for i in range(7)]}


def viagem(saida, ate=3000, atraso_envio=0):
    """Registros (t, lat, lon, shape, minuto_utc) de um ônibus que sai do início em `saida`."""
    return [(saida + k * 10, LAT, lon(10 * k * 10), "S1", saida + k * 10 + atraso_envio)
            for k in range(int(ate / 100) + 1)]


def detector(gps):
    return Detector(Passagens(SHAPES, PONTOS, gps, {v: "371" for v in gps}))


def test_passagem_interpolada_no_tempo_certo():
    det = detector({"V1": viagem(1000)})
    det.avancar(2000)
    # P0 é o início e P6 o fim exato do traçado: como no gabarito oficial, só conta o que fica entre dois registros
    assert [round(det.p.no_ponto[("S1", f"P{i}")][0][0]) for i in range(1, 6)] == [1050, 1100, 1150, 1200, 1250]


def test_regra_do_instante_nao_usa_registro_ainda_nao_recebido():
    det = detector({"V1": viagem(1000, atraso_envio=600)})   # servidor só recebe 10 min depois
    det.avancar(1400)
    assert not det.p.no_ponto
    det.avancar(2000)
    assert ("S1", "P1") in det.p.no_ponto


def test_comboio_precisa_de_tres_pontos_juntos():
    gps = {"V1": viagem(1000), "V2": viagem(1030)}
    det = detector(gps)
    det.avancar(1120)                                   # passaram juntos só em 2 pontos
    assert not det.eventos
    det.avancar(2000)
    [ev] = det.eventos.values()
    assert ev.tipo == "comboio" and ev.modelo_detector == "regra-comboio-v1" and "V1" in ev.descricao


def test_buraco_e_um_evento_so_enquanto_anda_pela_linha():
    gps = {f"V{i}": viagem(1000 + 300 * i) for i in range(8)}   # um ônibus a cada 5 min, depois nenhum
    det = detector(gps)
    for T in range(1000, 1000 + 300 * 7 + 3000, 30): det.avancar(T)
    buracos = [e for e in det.eventos.values() if e.tipo == "buraco"]
    assert len(buracos) == 1
    assert buracos[0].servico == "371" and "V7" in buracos[0].evidencia and 0 < buracos[0].confianca <= 1


def test_evidencia_nunca_e_posterior_ao_horario_do_evento():
    import re
    from app.previsao.modelo import ts
    gps = {f"V{i}": viagem(1000 + 300 * i) for i in range(8)} | {"W1": viagem(5000), "W2": viagem(5030)}
    det = detector(gps)
    for T in range(1000, 9000, 30): det.avancar(T)
    assert det.eventos
    for ev in det.eventos.values():
        for hora in re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", ev.evidencia):
            assert ts(hora) <= ts(ev.detectado_em), (ev.id_evento, hora, ev.detectado_em)


def test_sem_buraco_quando_os_onibus_seguem_passando():
    gps = {f"V{i}": viagem(1000 + 300 * i) for i in range(20)}
    det = detector(gps)
    for T in range(1000, 1000 + 300 * 15, 30): det.avancar(T)
    assert not [e for e in det.eventos.values() if e.tipo == "buraco"]


# --- desvio ---
from app.previsao.modelo import KY, LAT0


def viagem_com_desvio(saida, sai_em=1100, volta_em=None, afastamento=300, parado=False):
    """Anda no traçado até `sai_em` metros, depois segue 'paralelo' a `afastamento` m da rota (ou para)."""
    regs = []
    for k in range(0, 70):
        d = min(10 * k * 10, 3000)
        t = saida + k * 10
        fora = d > sai_em and (volta_em is None or d < volta_em)
        if fora and parado: d = sai_em + 10
        lat = LAT0 + (afastamento / KY if fora else 0.0) if fora else LAT
        regs.append((t, lat, lon(d), "S1", t))
    return regs


def desvios(det): return [e for e in det.eventos.values() if e.tipo == "desvio"]


def test_desvio_de_um_onibus_tem_confianca_baixa():
    det = detector({"V1": viagem_com_desvio(1000)})
    for T in range(1000, 1700, 30): det.avancar(T)
    [ev] = desvios(det)
    assert ev.id_veiculo == "V1" and ev.confianca == 0.4 and ev.stop_id == "P2" and ev.modelo_detector == "regra-desvio-v1"


def test_dois_onibus_no_mesmo_desvio_confirmam():
    det = detector({"V1": viagem_com_desvio(1000), "V2": viagem_com_desvio(1300)})
    for T in range(1000, 2100, 30): det.avancar(T)
    assert sorted(e.confianca for e in desvios(det)) == [0.4, 0.75]


def test_sem_desvio_parado_longe_ou_que_nunca_esteve_no_tracado():
    parado = detector({"V1": viagem_com_desvio(1000, parado=True)})
    nunca = detector({"V1": viagem_com_desvio(1000, sai_em=-1)})
    curto = detector({"V1": viagem_com_desvio(1000, volta_em=1600)})   # só 1 min fora
    for det in (parado, nunca, curto):
        for T in range(1000, 1700, 30): det.avancar(T)
        assert not desvios(det)


# --- atraso ---
from types import SimpleNamespace as NS


def viagem_lenta(saida, vel):
    """Ônibus a `vel` m/s do começo ao fim do traçado, GPS a cada 10 s."""
    n = int(3000 / (vel * 10)) + 1
    return [(saida + 10 * k, LAT, lon(min(vel * 10 * k, 3000)), "S1", saida + 10 * k) for k in range(n)]


def detector_com_tempo_tipico(gps, transito=1.0):
    """Tempo típico de 50 s por trecho de 500 m (10 m/s); `transito` = fator dos outros ônibus agora."""
    acum = np.array([50.0 * i for i in range(7)])
    prev = NS(perfis={"S1": (np.array([500.0 * i for i in range(7)]), acum)},
              condicoes=lambda T: {(f"P{i}", f"P{i + 1}"): transito for i in range(6)},
              preve=lambda v, sid, T: None)
    return Detector(Passagens(SHAPES, PONTOS, gps, {v: "371" for v in gps}), previsor=prev)


def atrasos(det): return [e for e in det.eventos.values() if e.tipo == "atraso"]


def test_onibus_lento_com_via_normal_e_atraso_do_veiculo():
    det = detector_com_tempo_tipico({"V1": viagem_lenta(1000, 2.0)})
    for T in range(1000, 3000, 30): det.avancar(T)
    [ev] = atrasos(det)
    assert ev.confianca == 0.7 and "parece o veículo" in ev.descricao and ev.modelo_detector == "regra-atraso-v1"


def test_via_lenta_quando_os_outros_tambem_estao_lentos():
    det = detector_com_tempo_tipico({"V1": viagem_lenta(1000, 2.0)}, transito=2.0)
    for T in range(1000, 3000, 30): det.avancar(T)
    [ev] = atrasos(det)
    assert ev.confianca == 0.5 and "parece a via" in ev.descricao   # abaixo do corte da triagem


def test_sem_atraso_no_tempo_normal():
    det = detector_com_tempo_tipico({"V1": viagem_lenta(1000, 9.0)})
    for T in range(1000, 2000, 30): det.avancar(T)
    assert not atrasos(det)
