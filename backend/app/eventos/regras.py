"""Detector de eventos (Nível 2) por regras. Roda a cada tick do replay, só com dado disponível em T.

Definições dos guias oficiais dos exemplos: comboio é intervalo menor que 2 min no mesmo ponto;
buraco é intervalo maior que o dobro da mediana. Cada evento é candidato, com evidência e confiança.
Limiares versionados no nome da regra (coluna modelo_detector).
"""
import datetime as dt

import numpy as np

from app.eventos.passagens import Passagens
from app.triagem.modelos import Evento

REGRA_BURACO, REGRA_COMBOIO = "regra-buraco-v1", "regra-comboio-v1"
COMBOIO_S = 120            # passagens com menos de 2 min de diferença
COMBOIO_MIN_PONTOS = 3     # o par precisa aparecer junto em 3 pontos (menos que isso pode ser ruído de GPS)
LINHA_FREQUENTE_S = 240    # mediana < 4 min: andar junto é quase normal, confiança cai
BURACO_FATOR = 2.0
BURACO_MIN_S = 600         # buraco de menos de 10 min não muda a vida do passageiro
JANELA_S = 3600            # mediana medida na última hora
MIN_INTERVALOS = 4
MIN_COBERTURA_S = 1800     # mediana só com pelo menos 30 min de passagens (início do replay tem pouco dado)
RIO = dt.timezone(dt.timedelta(hours=-3))


def iso(t): return dt.datetime.fromtimestamp(round(t), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def hora_rio(t): return dt.datetime.fromtimestamp(t, RIO).strftime("%Hh%M")
def minutos(s): return f"{s / 60:.0f} min"


class Detector:
    def __init__(self, passagens: Passagens, nomes: dict | None = None, previsor=None):
        """`previsor` (opcional) confere se há ônibus previsto chegando antes de abrir um buraco."""
        self.p, self.nomes, self.previsor = passagens, nomes or {}, previsor
        self.eventos: dict[str, Evento] = {}
        self._chaves: dict[tuple, str] = {}       # chave do evento -> id (um evento por situação)
        self._pares: dict[tuple, list] = {}       # (shape, v1, v2) -> [(stop_id, t1, t2)]

    def _nome(self, sid): return self.nomes.get(sid, sid)

    def _servico(self, v): return self.p.servico.get(v, "")

    def _registrar(self, chave, **campos) -> Evento:
        """Cria o evento na primeira vez. Depois só sobe a confiança: descrição e evidência ficam como em
        `detectado_em`, para nenhuma evidência ser posterior ao horário do evento (regra do instante)."""
        if chave in self._chaves:
            ev = self.eventos[self._chaves[chave]]
            if campos["confianca"] <= ev.confianca: return ev
            novo = ev.model_copy(update={"confianca": campos["confianca"]})
        else:
            novo = Evento(id_evento=f"ev-{len(self.eventos) + 1:04d}", **campos)
            self._chaves[chave] = novo.id_evento
        self.eventos[novo.id_evento] = novo
        return novo

    def _mediana(self, s, sid, T):
        ts = [t for t, _ in self.p.no_ponto.get((s, sid), ()) if t >= T - JANELA_S]
        if len(ts) <= MIN_INTERVALOS or ts[-1] - ts[0] < MIN_COBERTURA_S: return None
        return float(np.median(np.diff(ts)))

    def avancar(self, T: float) -> list[Evento]:
        """Avança o replay até T e devolve os eventos criados ou atualizados neste tick."""
        novas = self.p.avancar(T)
        mudaram = {e.id_evento: e for e in self._comboios(novas, T)}
        mudaram.update({e.id_evento: e for e in self._buracos(T)})
        return list(mudaram.values())

    def _comboios(self, novas, T):
        out = []
        for t, v, s, sid in novas:
            lista = self.p.no_ponto[(s, sid)]
            i = lista.index((t, v))
            if i == 0: continue
            t0, v0 = lista[i - 1]
            if v0 == v or t - t0 >= COMBOIO_S: continue
            par = (s,) + tuple(sorted((v0, v)))
            self._pares.setdefault(par, []).append((sid, t0, t))
            juntos = self._pares[par]
            if len(juntos) < COMBOIO_MIN_PONTOS: continue
            mediana = self._mediana(s, sid, T)
            frequente = mediana is not None and mediana < LINHA_FREQUENTE_S
            conf = 0.4 if frequente else min(0.9, 0.6 + 0.05 * (len(juntos) - COMBOIO_MIN_PONTOS))
            serv = self._servico(v)
            nota = " A linha é muito frequente, então andar junto pode ser normal." if frequente else ""
            out.append(self._registrar(
                ("comboio",) + par, detectado_em=iso(T), tipo="comboio", servico=serv, id_veiculo=par[1],
                stop_id=sid, modelo_detector=REGRA_COMBOIO, confianca=conf,
                descricao=f"Linha {serv}: {par[1]} e {par[2]} passaram juntos em {len(juntos)} pontos, "
                          f"o último {self._nome(sid)} com {t - t0:.0f} s de diferença.{nota}",
                evidencia="; ".join(f"{a}: {par[1] if t1 <= t2 else par[2]} às {iso(min(t1, t2))} e o outro às {iso(max(t1, t2))}"
                                    for a, t1, t2 in juntos[-3:])))
        return out

    def _buracos(self, T):
        """Buraco = muito tempo sem passar ônibus da linha depois de um certo veículo.
        O mesmo buraco anda pela linha de ponto em ponto atrás desse veículo, então ele é a chave do
        evento: um evento por (traçado, último veículo antes do buraco), no ponto onde o buraco é maior."""
        pior = {}
        for (s, sid), lista in self.p.no_ponto.items():
            mediana = self._mediana(s, sid, T)
            if mediana is None: continue
            t_ult, v_ult = lista[-1]
            aberto = T - t_ult
            if aberto < max(BURACO_MIN_S, BURACO_FATOR * mediana): continue
            if (s, v_ult) not in pior or aberto > pior[(s, v_ult)][0]: pior[(s, v_ult)] = (aberto, sid, mediana, t_ult)
        out = []
        for (s, v_ult), (aberto, sid, mediana, t_ult) in pior.items():
            proxima = self._proxima_chegada(s, sid, T)
            if proxima is not None and proxima - T < 300: continue   # já tem ônibus chegando: fecha logo
            serv = self._servico(v_ult)
            if self.previsor is None:      # sem previsão, não dizemos nada sobre o próximo ônibus
                conf, prev = 0.6, "sem previsão do próximo ônibus"
            elif proxima is None:
                conf, prev = 0.75, "nenhum ônibus previsto nos próximos 30 min"
            else:
                conf, prev = 0.6, f"próximo previsto em {minutos(proxima - T)}"
            vezes = f"{aberto / mediana:.1f}".replace(".", ",")
            out.append(self._registrar(
                ("buraco", s, v_ult), detectado_em=iso(T), tipo="buraco", servico=serv, id_veiculo="",
                stop_id=sid, modelo_detector=REGRA_BURACO, confianca=conf,
                descricao=f"Linha {serv}: {minutos(aberto)} sem passar no ponto {self._nome(sid)}, "
                          f"{vezes} vezes o intervalo mediano da última hora ({minutos(mediana)}); {prev}.",
                evidencia=f"gps: última passagem neste ponto foi de {v_ult} às {iso(t_ult)}; "
                          f"intervalo mediano {mediana:.0f} s na última hora"))
        return out

    def _proxima_chegada(self, s, sid, T):
        if self.previsor is None: return None
        ts = [self.previsor.preve(v, sid, T) for v in self.p.gps if self.p.shape_atual(v) == s]
        ts = [t for t in ts if t is not None]
        return min(ts) if ts else None
