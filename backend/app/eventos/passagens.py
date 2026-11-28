"""Passagens dos veículos pelos pontos, calculadas aos poucos conforme o replay anda.

Mesmo algoritmo das chegadas observadas oficiais (docs/desafio/chegadas.md): projeta o GPS no
traçado, ignora registro a mais de 60 m (e quebra a sequência), interpola a passagem entre dois
registros seguidos com até 90 s e 1.500 m, recuo de mais de 400 m começa uma nova volta e cada
ponto conta uma vez por volta.

Regra do instante: um registro só entra quando `datetime < T` e `minuto_utc < T`.
"""
import bisect
import collections

import numpy as np

from app.previsao.modelo import projeta, xy

MAX_AFASTAMENTO = 60
MAX_DT = 90
MAX_DD = 1500
RECUO_NOVA_VOLTA = 400
LONGE_DO_TRACADO = 150     # m: a partir daqui o registro conta como "fora do traçado" para o detector de desvio


class Passagens:
    def __init__(self, shapes: dict, pontos: dict, gps: dict, servico: dict):
        """`shapes`, `pontos`, `gps` e `servico` no formato do Previsor (app/previsao/modelo.py)."""
        self.shapes, self.pontos, self.gps, self.servico = shapes, pontos, gps, servico
        self._dist_pontos = {s: np.array([d for _, d in pts]) for s, pts in pontos.items() if pts}
        self._proximo = collections.defaultdict(int)   # índice do próximo registro de cada veículo
        self._estado = {}                               # id_veiculo -> [shape, dist, t, pontos já passados na volta]
        self.no_ponto = collections.defaultdict(list)   # (shape, stop_id) -> [(t, id_veiculo)] ordenado
        # id_veiculo -> registros seguidos longe do traçado: [(t, afastamento, x, y)], e a última distância boa
        self.fora = {}
        self.T = None

    def avancar(self, T: float) -> list[tuple]:
        """Processa o GPS disponível até T. Devolve as passagens novas: (t, id_veiculo, shape, stop_id)."""
        novas = []
        for v, regs in self.gps.items():
            i = self._proximo[v]
            while i < len(regs) and regs[i][0] < T and regs[i][4] < T:
                novas.extend(self._registro(v, regs[i]))
                i += 1
            self._proximo[v] = i
        for t, v, s, sid in novas:
            bisect.insort(self.no_ponto[(s, sid)], (t, v))
        self.T = T
        return novas

    def _registro(self, v, reg):
        t, lat, lon, s, _ = reg
        if s not in self.shapes or s not in self._dist_pontos:
            self._estado.pop(v, None)
            return []
        est = self._estado.get(v)
        if est is None or est[0] != s:
            est = self._estado[v] = [s, None, None, set()]
            self.fora.pop(v, None)
        _, prev_d, prev_t, passados = est
        x, y = xy(lat, lon)
        d, afast = projeta(float(x), float(y), self.shapes[s], prev_d)
        if afast > LONGE_DO_TRACADO:
            self.fora.setdefault(v, {"ultima_dist": prev_d, "regs": []})["regs"].append((t, float(afast), float(x), float(y)))
        elif afast <= MAX_AFASTAMENTO:
            self.fora.pop(v, None)   # voltou ao traçado
        if afast > MAX_AFASTAMENTO:
            est[2] = None            # quebra a sequência, mantém a última distância boa
            return []
        if prev_d is not None and d < prev_d - RECUO_NOVA_VOLTA:
            passados.clear()
            prev_t = None
        novas = []
        if prev_t is not None and 0 < t - prev_t <= MAX_DT and 0 < d - prev_d <= MAX_DD:
            sd = self._dist_pontos[s]
            for n in np.flatnonzero((sd > prev_d) & (sd <= d)):
                sid = self.pontos[s][n][0]
                if sid in passados: continue
                passados.add(sid)
                novas.append((prev_t + (sd[n] - prev_d) / (d - prev_d) * (t - prev_t), v, s, sid))
        est[1], est[2] = d, t
        return novas

    def shape_atual(self, v):
        est = self._estado.get(v)
        return est[0] if est else None
