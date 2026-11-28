"""Modo ao vivo: GPS atual da API da SMTR alimentando o mesmo Previsor do replay.

A API devolve um minuto de recebimento (`datetime_servidor`) por consulta, em páginas de até
5.000 registros. Buscamos cada minuto depois que ele fecha, aplicamos a mesma limpeza do replay
(`modelo.registro`) e trocamos o GPS do Previsor de uma vez, para as rotas nunca verem meio minuto.

Diferença do replay: cerca de 40% da frota (fornecedor Zirix) chega sem `shape_id`. Deduzimos o
traçado pela linha (`servico`) e pelo sentido em que o ônibus anda sobre ele (`infere_shape`).
"""
import collections, json, os, time, urllib.parse, urllib.request
import numpy as np
from app.previsao.modelo import JANELA_POSICAO, JANELA_RECENTE, iso, projeta, registro, xy

URL = os.getenv("SMTR_API_URL", "https://its.mobilidade.rio/v1/geolocalizacao/veiculos")
GUARDA = JANELA_RECENTE + JANELA_POSICAO + 300   # s de GPS guardados (trânsito recente + folga)
ATRASO = 5                                       # s depois de o minuto fechar para buscá-lo
PAUSA = 0.25                                     # s entre páginas: 4 req/s, abaixo do limite de 5


def baixa_minuto(M):
    """Todos os registros de ônibus recebidos no minuto que começa em M (epoch)."""
    regs, cursor = [], None
    while True:
        q = {"minuto_utc": iso(M), "limit": 5000, "modo": "onibus"}
        if cursor: q["cursor"] = cursor
        with urllib.request.urlopen(f"{URL}?{urllib.parse.urlencode(q)}", timeout=30) as r:
            d = json.load(r)
        regs += d["data"]; cursor = d.get("next_cursor")
        if not cursor or not d["data"]: return regs
        time.sleep(PAUSA)


def infere_shape(p, servico, pontos, anterior=""):
    """Traçado da linha em que os últimos `pontos` [(t, lat, lon)] cabem (≤ 60 m) andando para a frente.
    Parado ou ambíguo: mantém o `anterior` se ainda couber, senão "" (fica sem previsão)."""
    cands = [s for s in p.catalogo["linhas"].get(servico, {}) if s in p.perfis]
    if not cands or not pontos: return ""
    X, Y = xy([q[1] for q in pontos], [q[2] for q in pontos])
    melhor, nota, cabe = "", None, set()
    for s in cands:
        proj = [projeta(float(x), float(y), p.shapes[s]) for x, y in zip(X, Y)]
        if max(o for _, o in proj) > 60: continue
        cabe.add(s)
        if proj[-1][0] - proj[0][0] < 30: continue   # parado ou contra o traçado: não diz o sentido
        o = float(np.mean([o for _, o in proj]))
        if nota is None or o < nota: melhor, nota = s, o
    return melhor or (anterior if anterior in cabe else "")


class AoVivo:
    """Relógio real + GPS da SMTR. `agora()` tem a mesma cara do Replay."""

    def __init__(self, previsor):
        self.p = previsor
        self.minutos = {}            # M -> [(id_veiculo, servico, registro)] já limpos
        self.erro = None             # última falha ao falar com a API (texto), None se a última deu certo
        self.ultimo = None           # último minuto recebido com sucesso
        self.falhas = collections.Counter()

    def agora(self): return time.time()

    def estado(self):
        return {"ultimo_minuto": iso(self.ultimo) if self.ultimo else None, "veiculos": len(self.p.gps), "erro": self.erro,
                "fonte": "API de GPS da SMTR, Prefeitura do Rio de Janeiro"}

    def ingere(self, M, brutos):
        """Limpa o minuto M, deduz traçados que faltam e troca o GPS do Previsor."""
        novos = collections.defaultdict(list)
        for r in brutos:
            q = registro(r, M)
            if q: novos[r["id_veiculo"]].append((r.get("servico") or "", q))
        linhas = []
        for v, lista in novos.items():
            lista.sort(key=lambda x: x[1])
            serv = next((s for s, _ in reversed(lista) if s), self.p.servico.get(v, ""))
            if any(not q[3] for _, q in lista):
                antes = self.p.gps.get(v, [])[-5:]
                s = infere_shape(self.p, serv, [q[:3] for q in antes] + [q[:3] for _, q in lista], antes[-1][3] if antes else "")
                lista = [(sv, q if q[3] else q[:3] + (s,) + q[4:]) for sv, q in lista]
            linhas += [(v, sv, q) for sv, q in lista]
        self.minutos[M] = linhas
        for velho in [m for m in self.minutos if m < M - GUARDA]: del self.minutos[velho]
        gps, servico = collections.defaultdict(list), {}
        for m in sorted(self.minutos):
            for v, sv, q in self.minutos[m]:
                gps[v].append(q)
                if sv: servico[v] = sv
        for v in gps: gps[v] = sorted(set(gps[v]))
        self.p.gps, self.p.servico = gps, servico   # troca de uma vez: as rotas leem sem trava

    def roda(self, inicio=900):
        """Laço do fundo: busca os últimos `inicio` s em ordem (a dedução do traçado precisa do passado) e depois cada minuto que fecha."""
        while True:
            fechado = int((time.time() - ATRASO) // 60 * 60) - 60
            falta = [M for M in range(fechado - inicio + 60, fechado + 60, 60) if M not in self.minutos]
            if not falta:
                time.sleep(5); continue
            try:
                self.ingere(falta[0], baixa_minuto(falta[0]))
                self.erro, self.ultimo = None, max(self.ultimo or 0, falta[0])
            except Exception as e:   # API fora ou resposta estranha: guarda o que já tem e tenta de novo
                self.erro = f"{type(e).__name__}: {e}"[:200]; print("ao vivo:", self.erro)
                self.falhas[falta[0]] += 1
                if self.falhas[falta[0]] >= 3: self.minutos[falta[0]] = []   # desiste do minuto e segue para o próximo
                time.sleep(10)
