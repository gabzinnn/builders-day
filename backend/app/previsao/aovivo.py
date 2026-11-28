"""Modo ao vivo: GPS atual da API da SMTR alimentando o mesmo Previsor do replay.

A API devolve um minuto de recebimento (`datetime_servidor`) por consulta, em páginas de até
5.000 registros. Buscamos cada minuto depois que ele fecha, aplicamos a mesma limpeza do replay
(`modelo.registro`) e trocamos o GPS do Previsor de uma vez, para as rotas nunca verem meio minuto.

Fonte padrão (D-010): o GTFS-Realtime vehicle-positions (`gtfsrt.py`), uma consulta a cada 30 s.
A API JSON antiga (`baixa_minuto`, FONTE_AOVIVO=its) caiu em 28/11 e ficou como alternativa.

Diferença do replay: cerca de 40% da frota (fornecedor Zirix) chega sem `shape_id`. Deduzimos o
traçado pela linha (`servico`) e pelo sentido em que o ônibus anda sobre ele (`infere_shape`).
"""
import collections, json, os, threading, time, urllib.parse, urllib.request
import numpy as np
from app.previsao import gtfsrt
from app.previsao.modelo import JANELA_POSICAO, JANELA_RECENTE, iso, projeta, registro, xy

URL = os.getenv("SMTR_API_URL", "https://its.mobilidade.rio/v1/geolocalizacao/veiculos")
FONTE = os.getenv("FONTE_AOVIVO", "gtfsrt")   # gtfsrt (padrão, D-010) ou its (API JSON antiga, fora do ar em 28/11)
INTERVALO_RT = 30                                # s entre consultas ao GTFS-Realtime: pedido da organização (IP do evento é compartilhado)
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
        self.qualidade = {}          # números do último minuto, para a saúde dos dados da Prefeitura
        self.falhas: list[float] = []   # horários (relógio real) das falhas da API, últimas 24 h

    def agora(self): return time.time()

    def estado(self):
        return {"ultimo_minuto": iso(self.ultimo) if self.ultimo else None, "veiculos": len(self.p.gps), "erro": self.erro,
                "fonte": ("GTFS-Realtime da SMTR (vehicle-positions), Prefeitura do Rio de Janeiro" if FONTE == "gtfsrt"
                          else "API de GPS da SMTR, Prefeitura do Rio de Janeiro")}

    def ingere(self, M, brutos):
        """Limpa o minuto M, deduz traçados que faltam e troca o GPS do Previsor."""
        novos = collections.defaultdict(list)
        vistos, duplicados, descartados = set(), 0, 0
        for r in brutos:
            chave = (r.get("id_veiculo"), r.get("datahora") or r.get("timestamp_gps") or r.get("datetime"))
            if chave in vistos: duplicados += 1
            vistos.add(chave)
            q = registro(r, M)
            if q and q[3] and q[3] not in self.p.perfis: q = q[:3] + ("",) + q[4:]   # traçado que o modelo não conhece: deduz
            if q: novos[r["id_veiculo"]].append((r.get("servico") or "", q))
            else: descartados += 1
        sem_shape = sum(1 for lista in novos.values() for _, q in lista if not q[3])
        self.qualidade = {"minuto": iso(M), "registros": len(brutos), "duplicados": duplicados, "descartados": descartados,
                          "sem_shape_id": sem_shape, "linhas_sem_shape_id": len({sv for lista in novos.values() for sv, q in lista if not q[3] and sv})}
        linhas = []
        for v, lista in novos.items():
            lista.sort(key=lambda x: x[1])
            serv = next((s for s, _ in reversed(lista) if s), self.p.servico.get(v, ""))
            if any(not q[3] for _, q in lista):
                antes = self.p.gps.get(v, [])[-5:]
                pontos = sorted([q[:3] for q in antes] + [q[:3] for _, q in lista])[-8:]   # em ordem de tempo: o passado pode chegar depois
                s = infere_shape(self.p, serv, pontos, antes[-1][3] if antes else "")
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

    def busca(self, M):
        """Baixa e ingere o minuto M. True se deu certo; falha fica em `erro` e não derruba o laço."""
        try:
            self.ingere(M, baixa_minuto(M))
            self.erro, self.ultimo = None, max(self.ultimo or 0, M)
            return True
        except Exception as e:   # a API devolve 500 de vez em quando, mais em minutos passados
            self.erro = f"{type(e).__name__}: {e}"[:200]; print("ao vivo:", M, self.erro)
            self.falhas = [t for t in self.falhas if time.time() - t < 86400] + [time.time()]
            return False

    def roda(self, inicio=900, intervalo=15):
        if FONTE == "gtfsrt": return self.roda_gtfsrt()
        self.roda_its(inicio, intervalo)

    def roda_gtfsrt(self):
        """Laço do fundo com o GTFS-Realtime: uma consulta a cada 30 s, nunca mais rápido.
        O feed é uma foto da frota (não tem minutos passados): cada foto entra no minuto em que foi
        baixada, e as duas fotos do mesmo minuto se somam. O passado vem de ir guardando as fotos."""
        tradutor = gtfsrt.Tradutor()
        threading.Thread(target=tradutor.carrega_estatico, daemon=True).start()   # 25 MB: não segura a primeira foto
        fotos = collections.defaultdict(dict)   # M -> {(id_veiculo, datetime): registro}
        while True:
            inicio = time.time(); M = int(inicio // 60 * 60)
            try:
                _, lista = gtfsrt.veiculos(gtfsrt.baixa())
                for v in lista:
                    r = tradutor.registro(v); fotos[M][(r["id_veiculo"], r["datetime"])] = r
                self.ingere(M, list(fotos[M].values()))
                self.erro, self.ultimo = None, max(self.ultimo or 0, M)
            except Exception as e:   # feed fora ou lento: guarda o motivo e tenta de novo na próxima volta
                self.erro = f"{type(e).__name__}: {e}"[:200]; print("ao vivo (GTFS-RT):", self.erro)
                self.falhas = [t for t in self.falhas if time.time() - t < 86400] + [time.time()]
            for velho in [m for m in fotos if m < M - 120]: del fotos[velho]
            time.sleep(max(1, INTERVALO_RT - (time.time() - inicio)))

    def roda_its(self, inicio=900, intervalo=15):
        """Laço do fundo, a cada `intervalo` s:
        1. o minuto corrente (parcial, mas é o que a API mais entrega; a cada volta vem mais completo);
        2. o minuto que acabou de fechar, até conseguir uma vez inteiro;
        3. um minuto do passado (`inicio` s) que ainda falta, do mais novo para o mais velho, uma tentativa só.
        Assim a tela tem ônibus logo depois de subir, mesmo com a API instável."""
        completos, tentados = set(), set()
        while True:
            agora = time.time(); M = int(agora // 60 * 60)
            self.busca(M)
            if M - 60 not in completos and agora - M >= ATRASO and self.busca(M - 60): completos.add(M - 60)
            velho = next((m for m in range(M - 120, M - inicio, -60) if m not in self.minutos and m not in tentados), None)
            if velho is not None:
                tentados.add(velho); self.busca(velho)
            tentados -= {m for m in tentados if m < M - inicio}; completos -= {m for m in completos if m < M - inicio}
            time.sleep(max(0, intervalo - (time.time() - agora)))
