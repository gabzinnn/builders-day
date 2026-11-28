"""Rotas diretas (sem baldeação): da origem ao destino, com os ônibus que estão chegando.

Para cada traçado, pega o ponto de embarque mais perto de quem vai (até RAIO_ORIGEM m) e, depois dele,
o ponto de desembarque mais perto do destino (até RAIO_DESTINO m). Só entra a rota que tem ônibus chegando
ao embarque a tempo de a pessoa chegar andando. O tempo no ônibus vem da mesma previsão do Nível 1
(o próprio veículo, até o ponto de desembarque). Tudo com o dado disponível em T.
"""
import numpy as np

from app.previsao.modelo import coordenada_no_shape, iso, latlon, xy

CAMINHADA_MS = 1.2        # m/s (~4,3 km/h)
RAIO_ORIGEM = 600         # m que a pessoa aceita andar até o ponto
RAIO_DESTINO = 800        # m que a pessoa aceita andar do ponto até o destino
MARGEM_EMBARQUE_S = 30    # chegar ao ponto até 30 s depois do ônibus ainda vale (ele para e embarca)


def indice(p):
    """Todas as paradas com coordenada (derivada do traçado) e o serviço/destino de cada traçado. Calculado uma vez."""
    if getattr(p, "_indice", None) is None:
        coords = {}
        for s, pts in p.pontos.items():
            for sid, d in pts:
                if sid not in coords: coords[sid] = coordenada_no_shape(p.shapes[s], d)
        ids = list(coords)
        x, y = xy([coords[i][0] for i in ids], [coords[i][1] for i in ids])
        shape = {s: (serv, destino) for serv, sentidos in p.catalogo["linhas"].items() for s, destino in sentidos.items()}
        p._indice = {"ids": ids, "coords": coords, "x": x, "y": y, "shape": shape}
    return p._indice


def paradas_perto(p, lat, lng, raio, limite=None):
    """[(stop_id, metros)] das paradas a até `raio` metros, da mais perto para a mais longe."""
    ix = indice(p)
    px, py = xy(lat, lng)
    dist = np.hypot(ix["x"] - float(px), ix["y"] - float(py))
    saida = [(ix["ids"][i], float(dist[i])) for i in np.argsort(dist) if dist[i] <= raio]
    return saida[:limite] if limite else saida


def trecho(shp, d0, d1, passo=40):
    """[[lat, lng], ...] do traçado entre `d0` e `d1` metros do início (um vértice a cada ~`passo` m)."""
    x, y, d = shp
    xs, ys, ultimo = [float(np.interp(d0, d, x))], [float(np.interp(d0, d, y))], d0
    for i in np.flatnonzero((d > d0) & (d < d1)):
        if d[i] - ultimo >= passo:
            xs.append(float(x[i])); ys.append(float(y[i])); ultimo = d[i]
    xs.append(float(np.interp(d1, d, x))); ys.append(float(np.interp(d1, d, y)))
    lat, lng = latlon(xs, ys)
    return [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lat, lng)]


def planejar(p, origem, destino, T, limite=8, onibus_por_rota=3):
    """Rotas diretas de `origem` (lat, lng) a `destino` (lat, lng) em T, da mais rápida (porta a porta) para a mais lenta."""
    ix = indice(p)
    perto_o = dict(paradas_perto(p, *origem, RAIO_ORIGEM))
    perto_d = dict(paradas_perto(p, *destino, RAIO_DESTINO))
    if not perto_o or not perto_d: return []
    nomes, chegadas, rotas = p.catalogo["nomes"], {}, []

    def no_ponto(sid):
        if sid not in chegadas: chegadas[sid] = p.proximos(sid, T)
        return chegadas[sid]

    def parada(sid, metros):
        lat, lng = ix["coords"][sid]
        return {"stop_id": sid, "nome": nomes.get(sid, sid), "lat": lat, "lng": lng, "metros": round(metros)}

    for s, pts in p.pontos.items():
        if s not in ix["shape"]: continue
        servico, destino_linha = ix["shape"][s]
        ids = [sid for sid, _ in pts]
        escolha = None
        for i in sorted((i for i, sid in enumerate(ids) if sid in perto_o), key=lambda i: perto_o[ids[i]]):
            depois = [j for j in range(i + 1, len(ids)) if ids[j] in perto_d]
            if depois: escolha = (i, min(depois, key=lambda j: perto_d[ids[j]])); break
        if escolha is None: continue
        i, j = escolha
        embarque, desembarque = ids[i], ids[j]
        anda_o, anda_d = perto_o[embarque] / CAMINHADA_MS, perto_d[desembarque] / CAMINHADA_MS
        onibus = []
        for t, v, serv in no_ponto(embarque):
            if serv != servico: continue
            pos = p.posicao(v, T)
            if pos is None or pos[0] != s: continue               # o veículo está em outro sentido da linha
            if t < T + anda_o - MARGEM_EMBARQUE_S: continue       # a pessoa não chega ao ponto a tempo
            t_fim = p.preve(v, desembarque, T)
            if t_fim is None or t_fim <= t: continue
            gps = p.posicao_gps(v, T)
            onibus.append({"id_veiculo": v, **({"lat": gps[0], "lng": gps[1]} if gps else {}),
                           "chega_embarque": iso(t), "minutos_ate_embarque": round((t - T) / 60, 1),
                           "chega_destino": iso(t_fim), "minutos_no_onibus": round((t_fim - t) / 60, 1),
                           "minutos_total": round((t_fim + anda_d - T) / 60, 1)})   # porta a porta, saindo agora
            if len(onibus) >= onibus_por_rota: break
        if not onibus: continue
        d_emb, d_des = pts[i][1], pts[j][1]
        rota = {"servico": servico, "destino": destino_linha, "shape_id": s,
                "embarque": parada(embarque, perto_o[embarque]), "desembarque": parada(desembarque, perto_d[desembarque]),
                "caminhada_m": round(perto_o[embarque] + perto_d[desembarque]), "minutos_total": onibus[0]["minutos_total"],
                "trecho": trecho(p.shapes[s], d_emb, d_des), "onibus": onibus}
        rotas.append({"trocas": 0, **rota, "pernas": [{k: rota[k] for k in ("servico", "destino", "shape_id", "embarque", "desembarque", "trecho", "onibus")}]})
    rotas.sort(key=lambda r: r["minutos_total"])
    return rotas[:limite]
