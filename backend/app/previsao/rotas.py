"""Peças comuns do planejador de rotas: paradas perto de um lugar, trecho do traçado e as rotas diretas."""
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


def planejar(p, origem, destino, T, limite=8):
    """Só as rotas diretas (sem troca), da mais rápida para a mais lenta. A busca está em app/previsao/planejador.py."""
    from app.previsao.planejador import planejar_rotas
    return planejar_rotas(p, origem, destino, T, limite, max_trocas=0)
