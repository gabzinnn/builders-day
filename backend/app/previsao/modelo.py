"""Nível 1: previsão de chegada veículo → ponto.

Ideia: a resposta oficial é a passagem do veículo pela distância do ponto ao longo do
traçado (shape). Então medimos tudo nessa mesma régua:
  1. posição atual = projeção do último GPS disponível no traçado (metros);
  2. tempo até o ponto = tempo típico entre as duas distâncias, aprendido por trecho
     (ponto → ponto seguinte) com as chegadas observadas dos sábados do histórico.

Geometria (xy, projeta, pontos_no_shape, carrega_gtfs) copiada de
scripts/chegadas_observadas.py do repositório oficial, para casar com o gabarito.
"""
import bisect, collections, csv, datetime as dt, gzip, io, json, lzma, pickle, zipfile
import numpy as np

LAT0 = -22.9
KX = 111320 * np.cos(np.radians(LAT0)); KY = 110540
VEL_PADRAO = 5.0          # m/s (18 km/h) quando a linha não tem histórico nenhum
JANELA_POSICAO = 300      # s: último registro até 5 min antes, como nos pedidos
JANELA_RECENTE = 1800    # s de passagens recentes para medir o trânsito de agora
PESO_TIPICO = 2          # quantas passagens recentes valem tanto quanto o histórico
USA_CONDICOES = True
AGREGA = np.median        # mediana venceu média, média aparada, filtro por hora e escala na validação de 21/11




def xy(lat, lon): return (np.asarray(lon, float) + 43.2) * KX, (np.asarray(lat, float) - LAT0) * KY
def latlon(x, y):
    """Inversa de xy(): metros do traçado → (lat, lon)."""
    return np.asarray(y, float) / KY + LAT0, np.asarray(x, float) / KX - 43.2


def coordenada_no_shape(shp, dist):
    """(lat, lon) do ponto do traçado a `dist` metros do início."""
    x, y, d = shp
    lat, lon = latlon(np.interp(dist, d, x), np.interp(dist, d, y))
    return round(float(lat), 6), round(float(lon), 6)


def trajeto_do_shape(shp, passo=40):
    """[[lat, lon], ...] do traçado para desenhar no mapa: guarda um vértice a cada `passo` metros (e o último)."""
    x, y, d = shp
    idx = [0]
    for i in range(1, len(d) - 1):
        if d[i] - d[idx[-1]] >= passo: idx.append(i)
    idx.append(len(d) - 1)
    lat, lon = latlon(x[idx], y[idx])
    return [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lat, lon)]


def registro(r, m):
    """(t, lat, lon, shape_id, minuto) de um registro de GPS recebido no minuto `m`, ou None.
    Descarta sem posição e relógio errado ou reenvio velho (mesma regra do gabarito). Vale para replay e ao vivo."""
    if r.get("latitude") is None or not r.get("datetime"): return None
    t = ts(r["datetime"])
    if t < m - 600 or t > m + 120: return None
    return (t, r["latitude"], r["longitude"], r.get("shape_id") or "", m)


def ts(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
def iso(t): return dt.datetime.fromtimestamp(round(t), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def abre(caminho):
    if caminho.endswith(".xz"): return lzma.open(caminho, "rt", encoding="utf-8")
    if caminho.endswith(".gz"): return gzip.open(caminho, "rt", encoding="utf-8")
    return open(caminho, encoding="utf-8")


def projeta(px, py, shp, prev=None, janela=(-150, 2500)):
    """Distância ao longo do shape do ponto mais próximo. Devolve (dist, afastamento)."""
    x, y, d = shp
    ax, ay, bx, by = x[:-1], y[:-1], x[1:], y[1:]
    vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy; L2[L2 == 0] = 1e-9
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / L2, 0, 1)
    qx, qy = ax + t * vx, ay + t * vy
    off = np.hypot(px - qx, py - qy); along = d[:-1] + t * np.sqrt(L2)
    if prev is not None:
        m = (along >= prev + janela[0]) & (along <= prev + janela[1])
        if m.any() and off[m].min() <= 60:
            i = np.flatnonzero(m)[np.argmin(off[m])]; return along[i], off[i]
    i = int(np.argmin(off)); return along[i], off[i]


def pontos_no_shape(seq, stops, shp):
    out = []; prev = None
    for n, sid in sorted(seq):
        if sid not in stops: continue
        px, py = xy(stops[sid][0], stops[sid][1])
        dist, off = projeta(float(px), float(py), shp, prev, janela=(-50, 6000))
        if off > 80: continue
        if prev is not None and dist <= prev: continue
        out.append((sid, dist)); prev = dist
    return out


def carrega_gtfs(caminho):
    """Devolve {shape_id: (shape_xyd, [(stop_id, dist), ...])}."""
    z = zipfile.ZipFile(caminho)
    rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
    stops = {r["stop_id"]: (float(r["stop_lat"]), float(r["stop_lon"])) for r in rd("stops.txt")}
    trip_por_shape = {}
    for r in rd("trips.txt"): trip_por_shape.setdefault(r["shape_id"], r["trip_id"])
    alvo = {t: s for s, t in trip_por_shape.items()}
    seq = collections.defaultdict(list)
    for r in rd("stop_times.txt"):
        s = alvo.get(r["trip_id"])
        if s: seq[s].append((int(r["stop_sequence"]), r["stop_id"]))
    pts = collections.defaultdict(list)
    for r in rd("shapes.txt"):
        pts[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lat"]), float(r["shape_pt_lon"])))
    out = {}
    for s, p in pts.items():
        if s not in seq: continue
        p.sort(); a = np.array([(q[1], q[2]) for q in p]); x, y = xy(a[:, 0], a[:, 1])
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        out[s] = ((x, y, d), pontos_no_shape(seq[s], stops, (x, y, d)))
    return out


def carrega_catalogo(caminho):
    """Nomes dos pontos e traçados de cada linha, para a tela escolher linha e ponto."""
    z = zipfile.ZipFile(caminho)
    rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
    nomes = {r["stop_id"]: r["stop_name"] for r in rd("stops.txt")}
    linhas = collections.defaultdict(dict)   # servico -> {shape_id: destino}
    for r in rd("trips.txt"): linhas[r["trip_short_name"]].setdefault(r["shape_id"], r["trip_headsign"])
    return {"nomes": nomes, "linhas": dict(linhas)}


def le_chegadas(caminhos):
    """{(id_veiculo, shape_id): [(t, stop_id), ...]} ordenado por tempo."""
    out = collections.defaultdict(list)
    for c in caminhos:
        with abre(c) as f:
            for r in csv.DictReader(f):
                out[(r["id_veiculo"], r["shape_id"])].append((ts(r["chegada_observada"]), r["stop_id"]))
    for v in out.values(): v.sort()
    return out


def treina(gtfs, chegadas):
    """Tempo típico (mediana) de cada trecho ponto→ponto seguinte, por shape.

    Devolve {shape_id: (dists, tempo_acumulado)}: o tempo típico para ir do início do
    traçado até cada ponto. Trecho sem histórico usa a velocidade mediana da linha.
    """
    amostras = collections.defaultdict(list)  # (shape, i) -> segundos do ponto i ao i+1
    indice = {s: {sid: i for i, (sid, _) in enumerate(pts)} for s, (_, pts) in gtfs.items()}
    for (_, s), lista in chegadas.items():
        idx = indice.get(s)
        if not idx: continue
        for (t1, a), (t2, b) in zip(lista, lista[1:]):
            i, j = idx.get(a), idx.get(b)
            if i is not None and j == i + 1 and 0 < t2 - t1 < 1800: amostras[(s, i)].append(t2 - t1)
    perfis = {}
    for s, (_, pts) in gtfs.items():
        if len(pts) < 2: continue
        dists = np.array([d for _, d in pts]); seg_d = np.diff(dists)
        seg_t = np.array([AGREGA(amostras[(s, i)]) if amostras.get((s, i)) else np.nan for i in range(len(seg_d))])
        ok = ~np.isnan(seg_t)
        vel = seg_d[ok].sum() / seg_t[ok].sum() if ok.any() and seg_t[ok].sum() > 0 else VEL_PADRAO
        seg_t[~ok] = seg_d[~ok] / vel
        perfis[s] = (dists, np.concatenate([[0], np.cumsum(seg_t)]))
    return perfis


class Previsor:
    def __init__(self, modelo):
        """`modelo`: caminho do .pkl ou o próprio dicionário (usado na calibração)."""
        if isinstance(modelo, str):
            with open(modelo, "rb") as f: modelo = pickle.load(f)
        self.shapes, self.pontos, self.perfis = modelo["shapes"], modelo["pontos"], modelo["perfis"]
        self.correcao = modelo.get("correcao", {})
        self.catalogo = modelo.get("catalogo", {"nomes": {}, "linhas": {}})
        self.gps = collections.defaultdict(list)   # id_veiculo -> [(t, lat, lon, shape, minuto)]
        self._cache = {}
        self._shapes_do_ponto = None
        self._condicoes = {}
        self._trajetos = {}                        # shape_id -> [[lat, lon], ...] (cache)
        self.servico = {}                          # id_veiculo -> último serviço (linha) informado

    def carrega_gps(self, caminhos, desde=None, ate=None):
        """Lê GPS limpando relógio errado e registro reenviado (mesma regra do gabarito)."""
        for c in caminhos:
            with abre(c) as f:
                for linha in f:
                    try: obj = json.loads(linha)
                    except json.JSONDecodeError: break   # arquivo truncado: para no último minuto inteiro
                    m = ts(obj["minuto_utc"])
                    if (desde and m < desde - max(900, JANELA_RECENTE)) or (ate and m >= ate): continue
                    for r in obj["registros"]:
                        q = registro(r, m)
                        if q is None: continue
                        if r.get("servico"): self.servico[r["id_veiculo"]] = r["servico"]
                        self.gps[r["id_veiculo"]].append(q)
        for v in self.gps: self.gps[v] = sorted(set(self.gps[v]))

    def posicao(self, id_veiculo, T):
        """(shape, [(t, dist), ...]) dos registros disponíveis em T no traçado atual, ou None."""
        chave = (id_veiculo, T)
        if chave not in self._cache:
            if len(self._cache) > 50_000: self._cache.clear()   # na API o T muda a cada consulta
            self._cache[chave] = self._posicao(id_veiculo, T)
        return self._cache[chave]

    def _posicao(self, id_veiculo, T):
        ant = [r for r in self.gps.get(id_veiculo, ()) if r[0] < T and r[4] < T]
        if not ant or T - ant[-1][0] > JANELA_POSICAO: return None
        s = ant[-1][3]
        if s not in self.shapes or s not in self.perfis: return None
        j = len(ant)
        while j > 0 and ant[j - 1][3] == s: j -= 1
        run = ant[j:][-40:]
        X, Y = xy([r[1] for r in run], [r[2] for r in run]); prev = None; off = 999; traj = []
        for q in range(len(run)):
            d, off = projeta(float(X[q]), float(Y[q]), self.shapes[s], prev)
            if off <= 60:
                if prev is not None and d < prev - 400: traj = []   # nova volta
                prev = d; traj.append((run[q][0], d))
        if not traj or off > 60: return None
        return s, traj

    def linhas_ativas(self):
        """Serviços com veículo no GPS carregado e traçado conhecido."""
        return sorted(set(self.servico.values()) & set(self.catalogo["linhas"]))

    def sugestao(self, T):
        """Uma linha, sentido e ponto com ônibus chegando em poucos minutos, para a tela já abrir com resposta."""
        for v in sorted(self.gps):   # ordem fixa: a mesma sugestão para o mesmo T
            serv = self.servico.get(v)
            pos = self.posicao(v, T) if serv in self.catalogo["linhas"] else None
            if pos is None or pos[0] not in self.catalogo["linhas"][serv]: continue
            s, traj = pos
            frente = [sid for sid, d in self.pontos[s] if d > traj[-1][1] + 30]
            if len(frente) >= 6: return {"servico": serv, "shape_id": s, "stop_id": frente[5]}
        return None

    def pontos_da_linha(self, servico):
        """[{shape_id, destino, trajeto, pontos: [{stop_id, nome, lat, lng}]}] de cada sentido da linha.

        lat/lng do ponto é a projeção dele no traçado (a menos de 80 m do ponto real, ver pontos_no_shape):
        assim o ponto cai sempre em cima da linha desenhada no mapa."""
        nomes = self.catalogo["nomes"]
        saida = []
        for s, destino in self.catalogo["linhas"].get(servico, {}).items():
            if s not in self.pontos: continue
            if s not in self._trajetos: self._trajetos[s] = trajeto_do_shape(self.shapes[s])
            pontos = []
            for sid, d in self.pontos[s]:
                lat, lng = coordenada_no_shape(self.shapes[s], d)
                pontos.append({"stop_id": sid, "nome": nomes.get(sid, sid), "lat": lat, "lng": lng})
            saida.append({"shape_id": s, "destino": destino, "trajeto": self._trajetos[s], "pontos": pontos})
        return saida

    def posicao_gps(self, id_veiculo, T):
        """(lat, lng) do último registro de GPS disponível em T (mesma regra da previsão), ou None se for velho demais."""
        regs = self.gps.get(id_veiculo, ())
        i = bisect.bisect_left(regs, (T,)) - 1
        while i >= 0 and regs[i][4] >= T: i -= 1      # ainda não recebido pelo servidor em T
        if i < 0 or T - regs[i][0] > JANELA_POSICAO: return None
        return regs[i][1], regs[i][2]

    def proximos(self, stop_id, T, horizonte=1800):
        """[(chegada, id_veiculo, servico)] dos veículos que passam no ponto em até `horizonte` s."""
        if self._shapes_do_ponto is None:
            self._shapes_do_ponto = collections.defaultdict(set)
            for s, pts in self.pontos.items():
                for sid, _ in pts: self._shapes_do_ponto[sid].add(s)
        shapes = self._shapes_do_ponto.get(stop_id, set())
        out = []
        for v, regs in self.gps.items():
            if not regs or regs[0][0] >= T: continue
            i = bisect.bisect_left(regs, (T,)) - 1
            if i < 0 or regs[i][3] not in shapes: continue   # filtro barato antes de projetar
            t = self.preve(v, stop_id, T)
            if t is not None and t - T <= horizonte: out.append((t, v, self.servico.get(v, "")))
        return sorted(out)

    def condicoes(self, T):
        """Trânsito de agora: {(stop_a, stop_b): fator} = tempo recente / tempo típico do trecho,
        medido com as passagens de todos os veículos nos últimos JANELA_RECENTE s (só dado disponível em T).
        Encolhido para 1 quando há poucas passagens."""
        if T in self._condicoes: return self._condicoes[T]
        razoes = collections.defaultdict(list)
        for v, regs in self.gps.items():
            i0 = bisect.bisect_left(regs, (T - JANELA_RECENTE,)); i1 = bisect.bisect_left(regs, (T,))
            ant = [r for r in regs[i0:i1] if r[4] < T]
            k = 0
            while k < len(ant):
                j = k; s = ant[k][3]
                while j < len(ant) and ant[j][3] == s: j += 1
                run = ant[k:j]; k = j
                if s not in self.perfis or len(run) < 2: continue
                pts = self.pontos[s]; sd = self.perfis[s][0]; acum = self.perfis[s][1]
                X, Y = xy([r[1] for r in run], [r[2] for r in run]); prev = pt = None; passou = {}
                for q, r in enumerate(run):
                    d, off = projeta(float(X[q]), float(Y[q]), self.shapes[s], prev)
                    if off > 60: pt = None; continue
                    if prev is not None and d < prev - 400: passou = {}; pt = None
                    if pt is not None and 0 < r[0] - pt <= 90 and 0 < d - prev <= 1500:
                        for n in np.flatnonzero((sd > prev) & (sd <= d)):
                            passou[n] = pt + (sd[n] - prev) / (d - prev) * (r[0] - pt)
                            if n - 1 in passou:
                                tip = acum[n] - acum[n - 1]
                                if tip > 0: razoes[(pts[n - 1][0], pts[n][0])].append((passou[n] - passou[n - 1]) / tip)
                    prev = d; pt = r[0]
        fat = {k: (len(r) * float(np.median(r)) + PESO_TIPICO) / (len(r) + PESO_TIPICO) for k, r in razoes.items()}
        if len(self._condicoes) > 100: self._condicoes.clear()
        self._condicoes[T] = fat
        return fat

    def bruta(self, s, traj, d_ponto, T=None):
        """(chegada sem correção, estado do veículo) para um ponto a `d_ponto` metros no traçado."""
        t0, d0 = traj[-1]
        dists, acum = self.perfis[s]
        if T is not None and USA_CONDICOES:
            fat = self.condicoes(T - T % 300); pts = self.pontos[s]   # recalcula a cada 5 min de dado
            seg = np.diff(acum) * np.array([min(max(fat.get((pts[n][0], pts[n + 1][0]), 1.0), 0.5), 2.5) for n in range(len(pts) - 1)])
            acum = np.concatenate([[0], np.cumsum(seg)])
        viagem = max(np.interp(d_ponto, dists, acum) - np.interp(d0, dists, acum), 0)
        return t0 + viagem, estado(traj)

    def preve(self, id_veiculo, stop_id, T):
        """Instante previsto (epoch) da chegada do veículo ao ponto, ou None."""
        pos = self.posicao(id_veiculo, T)
        if pos is None: return None
        s, traj = pos
        alvo = [d for sid, d in self.pontos[s] if sid == stop_id and d > traj[-1][1] - 30]
        if not alvo: return None
        t, est = self.bruta(s, traj, alvo[0], T)
        t = max(T, t)
        return max(T, t + self.correcao.get((est, faixa(t - T)), 0))


def estado(traj):
    """'terminal' (no começo do traçado), 'parado' (andou < 0,5 m/s nos últimos 3 min ou sem histórico) ou 'andando'.
    Parado e no terminal o tempo típico subestima: o ônibus ainda vai esperar."""
    t0, d0 = traj[-1]
    if d0 < 200: return "terminal"
    ta, da = next(((t, d) for t, d in traj if t >= t0 - 180), traj[0])
    if t0 - ta < 30 or (d0 - da) / (t0 - ta) < 0.5: return "parado"
    return "andando"


def faixa(segundos): return int(min(max(segundos, 0) // 60, 25))


def calibra(previsor, chegadas_do_dia, instantes, k=15):
    """Resíduos (real − previsto sem correção) por (estado, faixa de minutos), num dia fora do treino.
    Os pedidos são montados como os oficiais: próximos k pontos à frente de cada veículo ativo."""
    res = collections.defaultdict(list)
    for T in instantes:
        for v in previsor.gps:
            pos = previsor.posicao(v, T)
            if pos is None: continue
            s, traj = pos
            for sid, d in [p for p in previsor.pontos[s] if p[1] > traj[-1][1] + 30][:k]:
                reais = chegadas_do_dia.get((v, sid), [])
                i = bisect.bisect_right(reais, T)
                if i == len(reais) or reais[i] - T > 1200: continue
                t, est = previsor.bruta(s, traj, d, T)
                t = max(T, t)
                res[(est, faixa(t - T))].append(reais[i] - t)
    return res
