"""Caminhada pelas ruas, não em linha reta.

Por que existe: em linha reta, a Urca fica "perto" do ponto do Museu Carmen Miranda (Flamengo), do outro lado da enseada,
e a rota mandava a pessoa andar pela água. Não temos um mapa de ruas, mas temos os traçados de todas as linhas (GTFS):
eles passam pelas ruas. A malha a pé é o grafo desses traçados (vértices juntados numa grade de CELULA m, com ligações
curtas entre traçados vizinhos para atravessar a rua). A distância a pé até um ponto é o caminho mais curto nessa malha,
mais o trecho reto (até ENTRADA m) entre o lugar e a rua mais próxima. Água, morro e muro sem rua não têm traçado: não
são atravessados. É uma estimativa (rua sem ônibus não entra), mas nunca atravessa a baía.
Lugar longe de rua com ônibus: procura a rua até 4 × ENTRADA m; só depois cai na linha reta com FATOR_RETA.
"""
import collections
import heapq
import math

import numpy as np

from app.previsao.modelo import xy
from app.previsao.rotas import paradas_perto

CELULA = 25        # m: vértices na mesma célula viram um nó só
LIGA = 45          # m: liga nós de traçados diferentes até essa distância (atravessar a rua, outra mão da avenida)
ENTRADA = 250      # m: do lugar até a rua com ônibus mais próxima, em linha reta
FATOR_RETA = 1.3   # sem rua por perto: linha reta com 30% a mais


def _malha(p):
    if getattr(p, "_malha_a_pe", None) is not None: return p._malha_a_pe
    chave_id, xs, ys = {}, [], []
    viz = collections.defaultdict(dict)
    def no(x, y):
        k = (int(x // CELULA), int(y // CELULA))
        if k not in chave_id: chave_id[k] = len(xs); xs.append(float(x)); ys.append(float(y))
        return chave_id[k]
    def liga(a, b):
        if a == b: return
        w = math.hypot(xs[a] - xs[b], ys[a] - ys[b])
        if w < viz[a].get(b, 1e18): viz[a][b] = w; viz[b][a] = w
    paradas_no = collections.defaultdict(list)   # nó -> [(stop_id, metros extras ao longo do traçado)]
    vistas = set()
    for s, (x, y, d) in p.shapes.items():
        ids = [no(a, b) for a, b in zip(x.tolist(), y.tolist())]
        for a, b in zip(ids, ids[1:]): liga(a, b)
        dv = np.asarray(d)
        for sid, dist in p.pontos.get(s, ()):
            if sid in vistas: continue
            vistas.add(sid)
            k = int(min(max(np.searchsorted(dv, dist), 0), len(ids) - 1))
            paradas_no[ids[k]].append((sid, abs(float(dv[k]) - float(dist))))
    grade = collections.defaultdict(list)
    for i, (k, _) in enumerate(sorted(chave_id.items(), key=lambda kv: kv[1])): grade[k].append(i)
    r = math.ceil(LIGA / CELULA)
    for (cx, cy), lista in list(grade.items()):
        for gx in range(cx - r, cx + r + 1):
            for gy in range(cy - r, cy + r + 1):
                for j in grade.get((gx, gy), ()):
                    for i in lista:
                        if i < j and math.hypot(xs[i] - xs[j], ys[i] - ys[j]) <= LIGA: liga(i, j)
    p._malha_a_pe = (xs, ys, viz, grade, paradas_no)
    return p._malha_a_pe


def paradas_a_pe(p, lat, lng, raio):
    """[(stop_id, metros a pé)] das paradas a até `raio` m andando pelas ruas, da mais perto para a mais longe."""
    xs, ys, viz, grade, paradas_no = _malha(p)
    px, py = (float(v) for v in xy(lat, lng))
    cx, cy, fila = int(px // CELULA), int(py // CELULA), []
    for entrada in (ENTRADA, 2 * ENTRADA, 4 * ENTRADA):   # longe de rua com ônibus: procura mais longe antes de desistir
        r = math.ceil(entrada / CELULA)
        fila = [(m, i) for gx in range(cx - r, cx + r + 1) for gy in range(cy - r, cy + r + 1) for i in grade.get((gx, gy), ())
                if (m := math.hypot(xs[i] - px, ys[i] - py)) <= entrada]
        if fila: break
    if not fila:
        return [(sid, m * FATOR_RETA) for sid, m in paradas_perto(p, lat, lng, raio / FATOR_RETA)]
    heapq.heapify(fila)
    melhor, achadas = {}, {}
    while fila:
        m, i = heapq.heappop(fila)
        if m > raio: break
        if i in melhor: continue
        melhor[i] = m
        for sid, extra in paradas_no.get(i, ()):
            if m + extra <= raio and m + extra < achadas.get(sid, 1e18): achadas[sid] = m + extra
        for j, w in viz[i].items():
            if j not in melhor and m + w <= raio: heapq.heappush(fila, (m + w, j))
    return sorted(achadas.items(), key=lambda a: a[1])
