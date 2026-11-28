"""Detector de eventos (Nível 2) por regras. Roda a cada tick do replay, só com dado disponível em T.

Definições dos guias oficiais dos exemplos: comboio é intervalo menor que 2 min no mesmo ponto;
buraco é intervalo maior que o dobro da mediana. Cada evento é candidato, com evidência e confiança.
Limiares versionados no nome da regra (coluna modelo_detector).
"""
import datetime as dt
import json
import os

import numpy as np

from app.eventos.passagens import Passagens
from app.triagem.modelos import Evento

REGRA_BURACO, REGRA_COMBOIO, REGRA_DESVIO, REGRA_ATRASO = "regra-buraco-v1", "regra-comboio-v1", "regra-desvio-v1", "regra-atraso-v1"
REGRA_NAO_SAIU = "regra-nao-saiu-v1"
COMBOIO_S = 120            # passagens com menos de 2 min de diferença
COMBOIO_MIN_PONTOS = 3     # o par precisa aparecer junto em 3 pontos (menos que isso pode ser ruído de GPS)
LINHA_FREQUENTE_S = 240    # mediana < 4 min: andar junto é quase normal, confiança cai
BURACO_FATOR = 2.0
BURACO_MIN_S = 600         # buraco de menos de 10 min não muda a vida do passageiro
JANELA_S = 3600            # mediana medida na última hora
MIN_INTERVALOS = 4
MIN_COBERTURA_S = 1800     # mediana só com pelo menos 30 min de passagens (início do replay tem pouco dado)
DESVIO_MIN_S = 180          # fora do traçado (> 150 m) por pelo menos 3 min...
DESVIO_MIN_REGISTROS = 5    # ...e em pelo menos 5 registros seguidos
DESVIO_GPS_RECENTE_S = 120  # o último registro fora do traçado tem até 2 min
DESVIO_MIN_ANDOU_M = 200    # parado longe do traçado é garagem ou terminal, não desvio
DESVIO_LONGE_DEMAIS_M = 3000  # a km do traçado: mais provável traçado errado no GPS do que desvio
DESVIO_VIZINHO_M = 800      # outro ônibus da linha fora do traçado perto daqui confirma o desvio
DESVIO_VIZINHO_S = 900
ATRASO_JANELA_S = 1200      # trechos do ônibus nos últimos 20 min (10 min era curto para o ônibus muito lento)...
ATRASO_MIN_TRECHOS = 3      # ...pelo menos 3 trechos seguidos ponto a ponto
ATRASO_MAX_TRECHOS = 4      # só os últimos 4: atraso pequeno espalhado em muitos trechos não é evento
ATRASO_MIN_S = 300          # pelo menos 5 min a mais que o tempo típico somado
ATRASO_FATOR = 1.5          # e pelo menos 1,5 vez o típico
ATRASO_INICIO_M = 300       # trechos no começo do traçado (terminal) não contam: lá o ônibus espera
VIA_LENTA = 1.3             # trânsito dos outros ônibus nos mesmos trechos 1,3 vez o típico: é a via
NAO_SAIU_INICIO_M = 2000      # passar por um ponto dos primeiros 2 km do traçado = a viagem saiu
NAO_SAIU_TOLERANCIA_S = 900   # 15 min de folga depois da saída esperada antes de alertar
NAO_SAIU_PERTO_M = 1500       # ônibus do traçado no começo dele com GPS recente: está saindo, só atrasado
NAO_SAIU_GPS_RECENTE_S = 300
NAO_SAIU_LINHA_VIVA_S = 1800  # a linha precisa ter algum ônibus no GPS nos últimos 30 min (senão é falta de dado)
NAO_SAIU_MAX_POR_LINHA = 1    # no máximo 1 alerta por linha por hora, para não inundar o /operador
NAO_SAIU_FREQUENTE_S = 600    # programação de menos de 10 min: quem cobre é o buraco, esta regra não olha
FREQUENCIAS = os.path.join(os.path.dirname(__file__), "..", "..", "modelo", "frequencias.json")
RIO = dt.timezone(dt.timedelta(hours=-3))


def iso(t): return dt.datetime.fromtimestamp(round(t), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def hora_rio(t): return dt.datetime.fromtimestamp(t, RIO).strftime("%Hh%M")
def minutos(s): return f"{s / 60:.0f} min"


def carrega_frequencias(caminho=FREQUENCIAS) -> dict:
    """Programação por traçado do GTFS (gerada por scripts/gerar_frequencias.py). Sem o arquivo, a regra fica desligada."""
    try:
        with open(caminho) as f: return json.load(f)
    except FileNotFoundError: return {}


def dia_do_servico(T):
    """S (sábado), D (domingo) ou U (dia útil), como os service_id do GTFS. Feriado não é tratado."""
    return {5: "S", 6: "D"}.get(dt.datetime.fromtimestamp(T, RIO).weekday(), "U")


def segundos_do_dia(T):
    d = dt.datetime.fromtimestamp(T, RIO)
    return d.hour * 3600 + d.minute * 60 + d.second


class Detector:
    def __init__(self, passagens: Passagens, nomes: dict | None = None, previsor=None, frequencias: dict | None = None):
        """`previsor` (opcional) confere se há ônibus previsto chegando antes de abrir um buraco.
        `frequencias` (opcional, de carrega_frequencias) liga a regra de viagem que não saiu."""
        self.p, self.nomes, self.previsor = passagens, nomes or {}, previsor
        self.frequencias = frequencias or {}
        self._saidas: dict[str, tuple] = {}         # shape -> (t, id_veiculo) da última saída vista no GPS
        self._servico_do_shape: dict[str, str] = {} # shape -> linha, de quem já andou nele no GPS
        self._nao_saiu_linha: dict[str, list] = {}  # linha -> instantes dos alertas (limite por hora)
        self.eventos: dict[str, Evento] = {}
        self._chaves: dict[tuple, str] = {}       # chave do evento -> id (um evento por situação)
        self._pares: dict[tuple, list] = {}       # (shape, v1, v2) -> [(stop_id, t1, t2)]
        self._fora_recente: dict[str, list] = {}  # shape -> [(t, id_veiculo, x, y)] de desvios candidatos
        self._trechos: dict[str, list] = {}       # id_veiculo -> [(t, shape, índice do ponto)] das últimas passagens
        self._indice: dict[str, dict] = {}        # shape -> {stop_id: índice}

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
        mudaram.update({e.id_evento: e for e in self._desvios(T)})
        mudaram.update({e.id_evento: e for e in self._atrasos(novas, T)})
        mudaram.update({e.id_evento: e for e in self._nao_saiu(novas, T)})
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

    def _ponto_antes(self, s, dist):
        """Último ponto do traçado antes da distância `dist` (onde o ônibus saiu da rota)."""
        antes = [sid for sid, d in self.p.pontos.get(s, ()) if dist is not None and d <= dist]
        return antes[-1] if antes else ""

    def _desvios(self, T):
        """Desvio = ônibus longe do traçado da própria linha por alguns minutos, andando e com GPS recente.
        Um ônibus só pode ser erro de GPS; dois da mesma linha no mesmo lugar quase certamente é desvio."""
        out = []
        for s, lista in self._fora_recente.items():
            lista[:] = [r for r in lista if T - r[0] <= DESVIO_VIZINHO_S]
        for v, fora in self.p.fora.items():
            regs = fora["regs"]
            if fora["ultima_dist"] is None: continue   # nunca esteve no traçado: shape errado no GPS, não desvio
            if len(regs) < DESVIO_MIN_REGISTROS or regs[-1][0] - regs[0][0] < DESVIO_MIN_S: continue
            if T - regs[-1][0] > DESVIO_GPS_RECENTE_S: continue
            xs, ys = np.array([r[2] for r in regs]), np.array([r[3] for r in regs])
            if np.hypot(xs.max() - xs.min(), ys.max() - ys.min()) < DESVIO_MIN_ANDOU_M: continue
            s = self.p.shape_atual(v)
            if s is None: continue
            t0, t1 = regs[0][0], regs[-1][0]
            maximo = max(r[1] for r in regs)
            recentes = [r for r in self._fora_recente.get(s, []) if T - r[0] <= DESVIO_VIZINHO_S and r[1] != v]
            vizinhos = sorted({r[1] for r in recentes if np.hypot(r[2] - xs[-1], r[3] - ys[-1]) <= DESVIO_VIZINHO_M})
            self._fora_recente.setdefault(s, []).append((t1, v, xs[-1], ys[-1]))
            if ("desvio", s, v, t0) in self._chaves: continue   # já registrado: texto e confiança ficam como nasceram
            if maximo > DESVIO_LONGE_DEMAIS_M:
                conf, nota = 0.3, " Muito longe do traçado: pode ser o traçado errado no GPS, não desvio."
            elif vizinhos:
                conf, nota = 0.75, f" Outro ônibus da linha também saiu do traçado aqui: {', '.join(vizinhos)}."
            else:
                conf, nota = 0.4, " Só este ônibus: pode ser erro de GPS."
            sid = self._ponto_antes(s, fora["ultima_dist"])
            serv = self._servico(v)
            out.append(self._registrar(
                ("desvio", s, v, t0), detectado_em=iso(T), tipo="desvio", servico=serv, id_veiculo=v, stop_id=sid,
                modelo_detector=REGRA_DESVIO, confianca=conf,
                descricao=f"Linha {serv}: {v} a mais de 150 m do traçado há {minutos(t1 - t0)}"
                          + (f", depois do ponto {self._nome(sid)}" if sid else "") + f".{nota}",
                evidencia=f"gps: {len(regs)} registros de {v} entre {iso(t0)} e {iso(t1)} a mais de 150 m do traçado "
                          f"{s} (até {maximo:.0f} m)"))
        return out

    def _atrasos(self, novas, T):
        """Atraso = o ônibus levou bem mais que o tempo típico nos últimos trechos (tempo típico por trecho
        do modelo do Nível 1). Se os outros ônibus estão lentos nos mesmos trechos, é a via; se não, o veículo."""
        perfis = getattr(self.previsor, "perfis", None)
        if not perfis: return []
        out = []
        for t, v, s, sid in sorted(novas):
            if s not in perfis: continue
            idx = self._indice.setdefault(s, {x: i for i, (x, _) in enumerate(self.p.pontos[s])})
            hist = [h for h in self._trechos.get(v, []) if h[1] == s and t - h[0] <= ATRASO_JANELA_S]
            self._trechos[v] = hist + [(t, s, idx[sid])]
            seq = self._trechos[v]
            pares = [(a, b) for a, b in zip(seq, seq[1:]) if b[2] == a[2] + 1
                     and self.p.pontos[s][a[2]][1] >= ATRASO_INICIO_M]
            if len(pares) < ATRASO_MIN_TRECHOS or pares[-1][1][0] != t: continue
            pares = pares[-ATRASO_MAX_TRECHOS:]
            acum = perfis[s][1]
            real = sum(b[0] - a[0] for a, b in pares)
            tipico = sum(acum[b[2]] - acum[a[2]] for a, b in pares)
            if tipico <= 0 or real - tipico < ATRASO_MIN_S or real < ATRASO_FATOR * tipico: continue
            if ("atraso", s, v) in self._chaves: continue
            pts = self.p.pontos[s]
            via = self._transito(T, [(pts[a[2]][0], pts[b[2]][0]) for a, b in pares])
            if via is not None and via >= VIA_LENTA:
                vezes = f"{via:.1f}".replace(".", ",")
                # trânsito geral: fica no eventos.csv, mas abaixo do corte da triagem (pouco a fazer no CCO)
                conf, causa = 0.5, f"Os outros ônibus também estão lentos nesses trechos ({vezes} vezes o normal): parece a via."
            else:
                conf, causa = 0.7, "Os outros ônibus nesses trechos estão no tempo normal: parece o veículo."
            de, ate = pts[pares[0][0][2]][0], pts[pares[-1][1][2]][0]
            serv = self._servico(v)
            out.append(self._registrar(
                ("atraso", s, v), detectado_em=iso(T), tipo="atraso", servico=serv, id_veiculo=v, stop_id=ate,
                modelo_detector=REGRA_ATRASO, confianca=conf,
                descricao=f"Linha {serv}: {v} levou {minutos(real)} de {self._nome(de)} até {self._nome(ate)}, "
                          f"{minutos(real - tipico)} a mais que o típico ({minutos(tipico)}). "
                          + causa,
                evidencia=f"gps: passagens de {v} em {len(pares) + 1} pontos seguidos, de {iso(pares[0][0][0])} a {iso(t)}; "
                          f"tempo típico do trecho pelo histórico dos sábados"))
        return out

    def _transito(self, T, trechos):
        """Mediana do trânsito de agora (tempo recente ÷ típico, de qualquer linha) nos trechos; None sem dado."""
        if self.previsor is None or not hasattr(self.previsor, "condicoes"): return None
        fat = self.previsor.condicoes(T - T % 300)
        vals = [fat[k] for k in trechos if k in fat]
        return float(np.median(vals)) if vals else None

    def _proxima_chegada(self, s, sid, T):
        if self.previsor is None: return None
        ts = [self.previsor.preve(v, sid, T) for v in self.p.gps if self.p.shape_atual(v) == s]
        ts = [t for t in ts if t is not None]
        return min(ts) if ts else None

    def _intervalo(self, s, T):
        """Intervalo programado (s) do traçado no instante T, ou None se não há viagem programada."""
        faixas = self.frequencias.get(dia_do_servico(T), {}).get(s)
        if not faixas: return None
        h = segundos_do_dia(T)
        ativos = [hw for ini, fim, hw in faixas if ini <= h < fim or ini <= h + 86400 < fim]
        return min(ativos) if ativos else None

    def _nao_saiu(self, novas, T):
        """Viagem que não saiu = o GTFS programa um ônibus a cada N min no traçado, mas nenhum passou pelo começo
        dele (primeiros 2 km) desde N min depois da última saída vista, com 15 min de folga.

        Para não acusar falta de dado como viagem que não saiu: o traçado precisa ter aparecido no GPS, a linha
        precisa ter ônibus com GPS na última meia hora, nenhum ônibus do traçado pode estar no começo dele, e um
        ônibus mais adiante que, pelo tempo típico, saiu depois da hora esperada conta como a viagem (saiu atrasada
        e o GPS falhou no começo). No máximo 2 alertas por linha por hora."""
        if not self.frequencias: return []
        gps = self.p.gps
        for t, v, s, sid in novas:
            d = dict(self.p.pontos.get(s, ())).get(sid)
            if d is not None and d <= NAO_SAIU_INICIO_M and t > self._saidas.get(s, (0,))[0]: self._saidas[s] = (t, v)
        linhas_vivas, ocupados, adiante = set(), set(), {}
        for v, i in self.p._proximo.items():
            if i == 0: continue
            r = gps[v][i - 1]
            serv = self.p.servico.get(v, "")
            if r[3]: self._servico_do_shape.setdefault(r[3], serv)
            if T - r[4] > NAO_SAIU_LINHA_VIVA_S: continue
            linhas_vivas.add(serv)
            est = self.p._estado.get(v)
            if est is None or est[1] is None or T - r[4] > NAO_SAIU_GPS_RECENTE_S: continue
            if est[1] <= NAO_SAIU_PERTO_M: ocupados.add(est[0])
            else: adiante.setdefault(est[0], []).append((v, est[1], r[0]))
        perfis = getattr(self.previsor, "perfis", None) or {}
        out = []
        for s, serv in self._servico_do_shape.items():
            if s in ocupados or serv not in linhas_vivas or s not in self.p.pontos: continue
            ultima = self._saidas.get(s)
            if ultima is None: continue   # nunca vimos este traçado sair: pode ser só falta de GPS no começo dele
            ref = ultima[0]
            h = self._intervalo(s, ref)
            if h is None or h < NAO_SAIU_FREQUENTE_S: continue   # linha muito frequente: quem cobre é o buraco
            esperada = ref + h
            if T - esperada < NAO_SAIU_TOLERANCIA_S or self._intervalo(s, esperada) is None: continue
            if s in perfis and any(t_v - float(np.interp(d_v, perfis[s][0], perfis[s][1])) >= esperada - h / 2
                                   for _, d_v, t_v in adiante.get(s, ())):
                continue   # já tem ônibus no caminho que saiu depois da hora: viagem atrasada, não perdida
            chave = ("viagem_nao_realizada", s, round(esperada))
            recentes = [x for x in self._nao_saiu_linha.get(serv, []) if T - x < 3600]
            if chave not in self._chaves and len(recentes) >= NAO_SAIU_MAX_POR_LINHA: continue
            faltam = 1 + int((T - esperada - NAO_SAIU_TOLERANCIA_S) // h)
            conf = 0.55 if faltam == 1 else min(0.8, 0.6 + 0.1 * (faltam - 1))   # uma viagem só fica abaixo do corte da triagem
            if chave in self._chaves and conf <= self.eventos[self._chaves[chave]].confianca: continue
            p0 = self.p.pontos[s][0][0]
            novo = chave not in self._chaves
            ev = self._registrar(
                chave, detectado_em=iso(T), tipo="viagem_nao_realizada", servico=serv, id_veiculo="", stop_id=p0,
                modelo_detector=REGRA_NAO_SAIU, confianca=conf,
                descricao=f"Linha {serv}: a viagem programada para sair do início ({self._nome(p0)}) por volta de "
                          f"{hora_rio(esperada)} não apareceu no GPS. A programação é um ônibus a cada {minutos(h)}; "
                          f"a última saída vista foi de {ultima[1]} às {hora_rio(ref)}.",
                evidencia=f"gtfs: frequencies.txt, traçado {s}, um ônibus a cada {h} s; gps: "
                          f"última passagem nos primeiros {NAO_SAIU_INICIO_M} m do traçado de {ultima[1]} às {iso(ref)}; "
                          f" nenhum ônibus do traçado nos primeiros {NAO_SAIU_PERTO_M} m com GPS dos últimos 5 min em {iso(T)}")
            if novo: self._nao_saiu_linha.setdefault(serv, []).append(T)
            out.append(ev)
        return out
