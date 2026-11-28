"""Fontes de verdade das ferramentas da triagem: replay, detector e registro, congelados no instante T.

Cada ferramenta só vê o que existe em T (regra do instante) e devolve um JSON pequeno.
"""
import bisect

import numpy as np

from app.eventos.regras import iso


class FontesReplay:
    def __init__(self, previsor, detector, registro, T: float, trava):
        self.prev, self.det, self.reg, self.T, self.trava = previsor, detector, registro, T, trava

    def _shapes(self, servico, stop_id=None):
        linhas = self.prev.catalogo["linhas"].get(servico, {})
        return [s for s in linhas if stop_id is None or (s, stop_id) in self.det.p.no_ponto] or list(linhas)

    def ver_evento(self, id_evento):
        ev = self.reg.eventos.get(id_evento)
        if ev is None: raise KeyError(f"evento {id_evento} não existe")
        return ev

    def passagens_no_ponto(self, stop_id, servico, minutos):
        minutos = max(10, min(int(minutos), 90))
        with self.trava:
            ts = sorted(t for s in self._shapes(servico, stop_id)
                        for t, _ in self.det.p.no_ponto.get((s, stop_id), ()) if self.T - minutos * 60 <= t < self.T)
        intervalos = [round(x / 60, 1) for x in np.diff(ts)]
        return {"ponto": self.prev.catalogo["nomes"].get(stop_id, stop_id), "linha": servico, "ultimos_minutos": minutos,
                "passagens": [iso(t) for t in ts[-8:]], "intervalos_min": intervalos[-8:],
                "mediana_intervalo_min": float(np.median(intervalos)) if intervalos else None,
                "minutos_desde_ultima": round((self.T - ts[-1]) / 60, 1) if ts else None}

    def proximas_chegadas(self, stop_id, servico):
        with self.trava:
            chegadas = [(t, v) for t, v, serv in self.prev.proximos(stop_id, self.T) if serv == servico][:4]
        return {"ponto": self.prev.catalogo["nomes"].get(stop_id, stop_id), "linha": servico, "agora": iso(self.T),
                "chegadas": [{"id_veiculo": v, "minutos": round((t - self.T) / 60, 1)} for t, v in chegadas]}

    def vizinhos_da_linha(self, servico):
        veiculos = []
        with self.trava:
            for v, regs in self.prev.gps.items():
                if self.prev.servico.get(v) != servico: continue
                i = bisect.bisect_left(regs, (self.T,)) - 1
                while i >= 0 and regs[i][4] >= self.T: i -= 1      # só o que o servidor já recebeu
                if i < 0: continue
                veiculos.append({"id_veiculo": v, "segundos_desde_ultimo_gps": round(self.T - regs[i][0]),
                                 "no_tracado": self.det.p.shape_atual(v) is not None})
        veiculos.sort(key=lambda x: x["segundos_desde_ultimo_gps"])
        return {"linha": servico, "veiculos": veiculos[:12], "total": len(veiculos)}

    def qualidade_gps(self, id_veiculo):
        with self.trava:
            regs = [r for r in self.prev.gps.get(id_veiculo, ()) if r[0] < self.T and r[4] < self.T and r[0] >= self.T - 600]
        if not regs: return {"id_veiculo": id_veiculo, "registros_ultimos_10_min": 0}
        sem_tracado = sum(1 for r in regs if r[3] not in self.prev.shapes)
        return {"id_veiculo": id_veiculo, "registros_ultimos_10_min": len(regs),
                "segundos_desde_ultimo_gps": round(self.T - regs[-1][0]),
                "percentual_sem_tracado": round(100 * sem_tracado / len(regs))}

    def decisoes_parecidas(self, tipo, servico):
        return {"decisoes": self.reg.decisoes_parecidas(tipo, servico)}
