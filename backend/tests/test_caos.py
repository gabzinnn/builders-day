"""Modo caos num traçado sintético: ônibus a 2 m/s saindo a cada 2 min (vários na rua ao mesmo tempo)."""
from types import SimpleNamespace as NS

import pytest

import app.operacao as operacao
from app.registro import Registro
from scripts.exportar_csvs import exportar
from tests.test_eventos import PONTOS, SHAPES, viagem_lenta

VEL, INTERVALO = 2.0, 120
DIST = dict(PONTOS["S1"])


class ReplayFalso:
    def __init__(self, T): self.T = T
    def agora(self): return self.T


def montar(tmp_path):
    gps = {f"V{i:02d}": viagem_lenta(1000 + INTERVALO * i, VEL) for i in range(50)}
    saida = {v: regs[0][0] for v, regs in gps.items()}

    def proximos(sid, T, horizonte=1800):   # previsão perfeita, inclusive de quem ainda vai sair do terminal
        out = []
        for v, regs in prev.gps.items():
            if not regs: continue
            t = saida[v] + DIST[sid] / VEL
            if T < t <= T + horizonte: out.append((t, v, "371"))
        return sorted(out)

    prev = NS(shapes=SHAPES, pontos=PONTOS, gps=gps, servico={v: "371" for v in gps}, proximos=proximos,
              catalogo={"nomes": {}, "linhas": {"371": {"S1": "Centro"}}}, preve=lambda v, sid, T: None)
    replay = ReplayFalso(1000)
    op = operacao.Operacao(prev, replay, Registro(str(tmp_path / "registro")))
    return op, replay, prev


def andar(op, replay, ate):
    while replay.T < ate:
        replay.T += 30; op.tick()


def test_remover_onibus_provoca_buraco_marcado_que_fura_a_fila(tmp_path):
    op, replay, prev = montar(tmp_path)
    andar(op, replay, 1000 + INTERVALO * 22)
    caso = op.caos.remover_onibus("371", "Ana (time)")
    assert caso["veiculos_removidos"] and caso["pedido_por"] == "Ana (time)"
    inicio = replay.T
    andar(op, replay, inicio + 900)
    provocados = [e for e in op.reg.eventos.values() if e.get("caos")]
    assert provocados and all(e["tipo"] == "buraco" for e in provocados)
    assert "modo caos" in provocados[0]["descricao"]
    assert op.fila_caos.qsize() == len(provocados)                      # furam a fila da triagem

    exportar(op.reg, str(tmp_path / "entregas"))
    with open(tmp_path / "entregas" / "eventos.csv") as f: assert "modo caos" not in f.read()


def test_caos_e_desfeito_quando_o_replay_recomeca(tmp_path):
    op, replay, prev = montar(tmp_path)
    andar(op, replay, 1000 + INTERVALO * 22)
    tamanhos = {v: len(r) for v, r in prev.gps.items()}
    caso = op.caos.remover_onibus("371", "Ana (time)")
    assert any(len(prev.gps[v]) < tamanhos[v] for v in caso["veiculos_removidos"])
    replay.T = 1000; op.tick()                                           # replay voltou ao começo
    assert {v: len(r) for v, r in prev.gps.items()} == tamanhos and not op.caos.ativos


def test_linha_desconhecida_e_limite_de_casos(tmp_path):
    op, replay, _ = montar(tmp_path)
    andar(op, replay, 1000 + INTERVALO * 22)
    with pytest.raises(LookupError): op.caos.remover_onibus("999", "Ana (time)")
    op.caos.ativos = [{}] * 3
    with pytest.raises(ValueError): op.caos.remover_onibus("371", "Ana (time)")


def test_motivo_do_operador_vira_aviso_com_impacto(tmp_path):
    op, replay, prev = montar(tmp_path)
    andar(op, replay, 1000 + INTERVALO * 22)
    caso = op.caos.remover_onibus("371", "Ana (time)", "Pneu furado na Av. Brasil")
    assert caso["categoria"] == "problema mecânico no ônibus" and caso["impacto_min"] >= 1
    assert "“Pneu furado na Av. Brasil”" in caso["aviso"] and f"cerca de {caso['impacto_min']} min" in caso["aviso"]


def test_ocorrencia_sem_tirar_onibus_vai_ao_passageiro(tmp_path):
    op, replay, prev = montar(tmp_path)
    andar(op, replay, 1000 + INTERVALO * 22)
    tamanhos = {v: len(r) for v, r in prev.gps.items()}
    caso = op.caos.lancar_ocorrencia("371", "Ana (time)", "trânsito parado na região", usar_ia=False)
    assert caso["categoria"] == "trânsito intenso" and caso["impacto_min"] >= 1 and "“trânsito parado na região”" in caso["aviso"]
    assert {v: len(r) for v, r in prev.gps.items()} == tamanhos                 # nenhum ônibus removido
    replay.T = 1000; op.tick()
    assert not op.caos.ocorrencias                                              # some quando o replay recomeça
