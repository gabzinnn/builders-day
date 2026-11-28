"""Rotas com uma baldeação (duas linhas): da origem ao ponto de troca na primeira, do ponto de troca ao destino na segunda.

Para cada par de traçados (A perto de quem vai, B perto do destino) procura pontos de troca: o mesmo ponto nos dois
traçados, ou pontos a até RAIO_TROCA m um do outro. O horário vem da previsão do Nível 1: o ônibus de A até o ponto de
troca, a caminhada, e o primeiro ônibus de B que ainda chega ao ponto de embarque depois disso. Tudo com o dado disponível em T.
Só entra rota em que existe ônibus de A a tempo e ônibus de B depois dele.
"""
import bisect
import collections
import math

from app.previsao.modelo import JANELA_POSICAO, iso
from app.previsao.rotas import CAMINHADA_MS, MARGEM_EMBARQUE_S, RAIO_DESTINO, RAIO_ORIGEM, indice, paradas_perto, trecho

RAIO_TROCA = 150        # m que a pessoa aceita andar de um ponto ao outro na troca
MARGEM_TROCA_S = 20     # chegar ao ponto de B até 20 s depois do ônibus ainda vale
MAX_A, MAX_B = 12, 20   # traçados de A (os que chegam antes) e de B (os mais perto do destino) examinados
CANDIDATAS_TROCA = 2    # pontos de troca testados por par de traçados (os de menor percurso)


def vizinhas(p, sid):
    """[(stop_id, metros)] do ponto e dos que ficam a até RAIO_TROCA m dele (ele mesmo primeiro, a 0 m).
    Usa uma grade de células de RAIO_TROCA m, montada uma vez: só olha as 9 células em volta, não as 7 mil paradas."""
    ix = indice(p)
    if "grade" not in ix:
        ix["xs"], ix["ys"] = ix["x"].tolist(), ix["y"].tolist()
        ix["pos"] = {s: i for i, s in enumerate(ix["ids"])}
        grade = collections.defaultdict(list)
        for i, (x, y) in enumerate(zip(ix["xs"], ix["ys"])): grade[(int(x // RAIO_TROCA), int(y // RAIO_TROCA))].append(i)
        ix["grade"], ix["viz"] = grade, {}
    if sid not in ix["viz"]:
        i = ix["pos"][sid]
        x0, y0 = ix["xs"][i], ix["ys"][i]
        cx, cy = int(x0 // RAIO_TROCA), int(y0 // RAIO_TROCA)
        perto = []
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for j in ix["grade"].get((gx, gy), ()):
                    m = math.hypot(ix["xs"][j] - x0, ix["ys"][j] - y0)
                    if j != i and m <= RAIO_TROCA: perto.append((ix["ids"][j], m))
        ix["viz"][sid] = [(sid, 0.0)] + sorted(perto, key=lambda a: a[1])
    return ix["viz"][sid]


def veiculos_por_shape(p, T):
    """{shape_id: [id_veiculo]} pelo último GPS disponível em T (mesma regra do instante). Reaproveitado por ~10 s."""
    chave = int(T // 10)
    guardado = getattr(p, "_por_shape", None)
    if guardado and guardado[0] == chave: return guardado[1]
    out = collections.defaultdict(list)
    for v, regs in p.gps.items():
        i = bisect.bisect_left(regs, (T,)) - 1
        while i >= 0 and regs[i][4] >= T: i -= 1
        if i < 0 or T - regs[i][0] > JANELA_POSICAO: continue
        out[regs[i][3]].append(v)
    p._por_shape = (chave, out)
    return out


def planejar_com_troca(p, origem, destino, T, limite=6):
    """Rotas com uma baldeação, da mais rápida (porta a porta) para a mais lenta."""
    ix = indice(p)
    perto_o = dict(paradas_perto(p, *origem, RAIO_ORIGEM))
    perto_d = dict(paradas_perto(p, *destino, RAIO_DESTINO))
    if not perto_o or not perto_d: return []
    nomes, por_shape = p.catalogo["nomes"], veiculos_por_shape(p, T)
    ids = {s: [sid for sid, _ in pts] for s, pts in p.pontos.items()}
    dist = {s: [d for _, d in pts] for s, pts in p.pontos.items()}

    cache_preve = {}
    def preve(v, sid, s):
        """Chegada prevista do veículo ao ponto, só se ele está no traçado `s` (e não no outro sentido da linha)."""
        chave = (v, sid)
        if chave not in cache_preve:
            pos = p.posicao(v, T)
            cache_preve[chave] = p.preve(v, sid, T) if pos is not None and pos[0] == s else None
        return cache_preve[chave]

    def parada(sid, metros):
        lat, lng = ix["coords"][sid]
        return {"stop_id": sid, "nome": nomes.get(sid, sid), "lat": lat, "lng": lng, "metros": round(metros)}

    def onibus(v, t_emb, t_fim):
        gps = p.posicao_gps(v, T)
        return {"id_veiculo": v, **({"lat": gps[0], "lng": gps[1]} if gps else {}),
                "chega_embarque": iso(t_emb), "minutos_ate_embarque": round((t_emb - T) / 60, 1),
                "chega_destino": iso(t_fim), "minutos_no_onibus": round((t_fim - t_emb) / 60, 1)}

    # A: traçados com embarque perto da pessoa e ônibus chegando a tempo
    lado_a = []
    for s in p.pontos:
        if s not in ix["shape"] or not por_shape.get(s): continue
        cand = [i for i, sid in enumerate(ids[s]) if sid in perto_o]
        if not cand: continue
        i = min(cand, key=lambda i: perto_o[ids[s][i]])
        anda = perto_o[ids[s][i]] / CAMINHADA_MS
        buses = sorted((t, v) for v in por_shape[s] if (t := preve(v, ids[s][i], s)) is not None and t >= T + anda - MARGEM_EMBARQUE_S)
        if buses: lado_a.append((buses[0][0], s, i, perto_o[ids[s][i]], buses[:3]))
    lado_a = sorted(lado_a)[:MAX_A]
    # B: traçados com desembarque perto do destino
    lado_b = []
    for s in p.pontos:
        if s not in ix["shape"] or not por_shape.get(s): continue
        cand = [k for k, sid in enumerate(ids[s]) if sid in perto_d]
        if cand:
            k = min(cand, key=lambda k: perto_d[ids[s][k]])
            lado_b.append((perto_d[ids[s][k]], s, k))
    lado_b = sorted(lado_b)[:MAX_B]

    chegadas_b = {}   # (traçado B, ponto de embarque) -> [(chegada, veículo)] dos veículos de B, em ordem
    def chegando(sb, y):
        if (sb, y) not in chegadas_b:
            chegadas_b[(sb, y)] = sorted((t, v) for v in por_shape[sb] if (t := preve(v, y, sb)) is not None)
        return chegadas_b[(sb, y)]

    melhores = {}   # (linha A, linha B) -> melhor rota
    for _, sa, i, metros_o, buses in lado_a:
        serv_a, destino_a = ix["shape"][sa]
        depois_a = {sid: j for j, sid in enumerate(ids[sa]) if j > i}
        for metros_d, sb, k in lado_b:
            serv_b, destino_b = ix["shape"][sb]
            if serv_b == serv_a: continue
            antes_b = {sid: j for j, sid in enumerate(ids[sb]) if j < k}
            trocas = sorted(((dist[sa][ja] - dist[sa][i]) + (dist[sb][k] - dist[sb][jb]) + 2 * m, x, y, m, ja, jb)
                            for x, ja in depois_a.items() for y, m in vizinhas(p, x) if (jb := antes_b.get(y)) is not None)
            for _, x, y, m, ja, jb in trocas[:CANDIDATAS_TROCA]:
                for t_emb, va in buses:
                    t_x = preve(va, x, sa)
                    if t_x is None or t_x <= t_emb: continue
                    chega_y = t_x + m / CAMINHADA_MS
                    t_fim_b = next(((ty, vb) for ty, vb in chegando(sb, y) if ty >= chega_y - MARGEM_TROCA_S), None)
                    if t_fim_b is None: continue
                    t_y, vb = t_fim_b
                    t_dest = preve(vb, ids[sb][k], sb)
                    if t_dest is None or t_dest <= t_y: continue
                    total = t_dest + metros_d / CAMINHADA_MS - T
                    chave = (serv_a, serv_b)
                    if chave in melhores and melhores[chave][0] <= total: break
                    perna_a = {"servico": serv_a, "destino": destino_a, "shape_id": sa, "embarque": parada(ids[sa][i], metros_o),
                               "desembarque": parada(x, 0), "trecho": trecho(p.shapes[sa], dist[sa][i], dist[sa][ja]), "onibus": [onibus(va, t_emb, t_x)]}
                    perna_b = {"servico": serv_b, "destino": destino_b, "shape_id": sb, "embarque": parada(y, m),
                               "desembarque": parada(ids[sb][k], metros_d), "trecho": trecho(p.shapes[sb], dist[sb][jb], dist[sb][k]), "onibus": [onibus(vb, t_y, t_dest)]}
                    melhores[chave] = (total, {
                        "trocas": 1, "servico": f"{serv_a} + {serv_b}", "destino": destino_b, "shape_id": f"{sa}+{sb}",
                        "embarque": perna_a["embarque"], "desembarque": perna_b["desembarque"],
                        "caminhada_m": round(metros_o + m + metros_d), "minutos_total": round(float(total) / 60, 1),
                        "trecho": perna_a["trecho"] + perna_b["trecho"], "onibus": perna_a["onibus"], "pernas": [perna_a, perna_b],
                        "troca": {"metros": round(m), "espera_min": round(max(0.0, t_y - chega_y) / 60, 1)}})
                    break
    return [r for _, r in sorted(melhores.values(), key=lambda x: x[0])][:limite]
