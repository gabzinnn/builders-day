"""Desenho dos trechos a pé pelas ruas de verdade (D-016).

Por que existe: o planejador já mede a caminhada pela malha dos traçados (a_pe.py), mas o mapa desenhava cada trecho a pé
como uma linha reta, que às vezes cortava prédios ou o mar. Aqui pedimos o caminho a um roteador de pedestres:

- WALK_ROUTER=osrm (padrão): servidor público OSRM a pé do OpenStreetMap, sem chave (OSRM_FOOT_URL troca o endereço).
- WALK_ROUTER=google: Google Routes API (modo WALK) com GOOGLE_MAPS_API_KEY; sem a chave, cai no OSRM.
- WALK_ROUTER=reta: não chama ninguém (útil em teste e se o serviço cair de vez).

Se o roteador falhar (fora do ar, lento, limite), o trecho sai como linha reta com `aproximado: true`, e o mapa desenha
tracejado. Nunca fingimos que a reta é rota real. O tempo e a escolha das rotas continuam vindo do planejador; o roteador
só desenha e informa os metros e segundos dele (campos novos, opcionais).

Educação com o serviço público: timeout curto, cache em memória por par de pontos arredondados, no máximo
MAX_CHAMADAS_POR_MIN chamadas por minuto no processo e só as primeiras ROTAS_COM_CAMINHO rotas de cada pedido.
"""
import json
import math
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, wait

TIMEOUT_S = 2.0
ROTAS_COM_CAMINHO = 3
MAX_CHAMADAS_POR_MIN = int(os.getenv("WALK_ROUTER_MAX_POR_MIN", "60"))
CACHE_MAX = 2000
OSRM_PADRAO = "https://routing.openstreetmap.de/routed-foot/route/v1/foot"
GOOGLE_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
CAMINHADA_MS = 1.2   # mesma velocidade do planejador, só para o tempo da reta

_cache: dict = {}
_trava = threading.Lock()
_chamadas: list[float] = []


def _http_get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "no-ponto-hackathon/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read())


def _http_post(url, corpo, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), method="POST", headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read())


def _metros(a, b):
    dy = (a[0] - b[0]) * 111_320
    dx = (a[1] - b[1]) * 111_320 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy)


def _reta(a, b):
    m = _metros(a, b)
    return {"coords": [[a[0], a[1]], [b[0], b[1]]], "metros": round(m), "segundos": round(m / CAMINHADA_MS), "fonte": "reta", "aproximado": True}


def _decodifica_polyline(s):
    """Polyline codificada do Google (precisão 5) -> [[lat, lng], ...]."""
    out, i, lat, lng = [], 0, 0, 0
    while i < len(s):
        for eixo in (0, 1):
            res, shift = 0, 0
            while True:
                c = ord(s[i]) - 63; i += 1
                res |= (c & 0x1F) << shift; shift += 5
                if c < 0x20: break
            d = ~(res >> 1) if res & 1 else res >> 1
            if eixo == 0: lat += d
            else: lng += d
        out.append([lat / 1e5, lng / 1e5])
    return out


def _osrm(a, b, get=_http_get):
    base = os.getenv("OSRM_FOOT_URL", OSRM_PADRAO).rstrip("/")
    d = get(f"{base}/{a[1]:.6f},{a[0]:.6f};{b[1]:.6f},{b[0]:.6f}?overview=full&geometries=geojson", TIMEOUT_S)
    r = d["routes"][0]
    coords = [[lat, lng] for lng, lat in r["geometry"]["coordinates"]]
    return {"coords": coords, "metros": round(r["distance"]), "segundos": round(r["duration"]), "fonte": "osrm", "aproximado": False}


def _google(a, b, chave, post=_http_post):
    corpo = {"origin": {"location": {"latLng": {"latitude": a[0], "longitude": a[1]}}},
             "destination": {"location": {"latLng": {"latitude": b[0], "longitude": b[1]}}}, "travelMode": "WALK"}
    # só os campos que usamos: a máscara deixa a chamada no nível de preço mais baixo
    d = post(GOOGLE_URL, corpo, {"X-Goog-Api-Key": chave, "X-Goog-FieldMask": "routes.distanceMeters,routes.duration,routes.polyline.encodedPolyline"}, TIMEOUT_S)
    r = d["routes"][0]
    return {"coords": _decodifica_polyline(r["polyline"]["encodedPolyline"]), "metros": int(r["distanceMeters"]),
            "segundos": int(str(r["duration"]).rstrip("s") or 0), "fonte": "google", "aproximado": False}


def _pode_chamar():
    with _trava:
        agora = time.monotonic()
        while _chamadas and agora - _chamadas[0] > 60: _chamadas.pop(0)
        if len(_chamadas) >= MAX_CHAMADAS_POR_MIN: return False
        _chamadas.append(agora); return True


def caminho_a_pe(a, b, get=_http_get, post=_http_post):
    """Caminho a pé de a até b ((lat, lng)): pelas ruas se o roteador responder, senão a reta marcada como aproximada."""
    a, b = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
    if _metros(a, b) < 15: return _reta(a, b) | {"aproximado": False}   # mesmo ponto: nada a desenhar
    qual = os.getenv("WALK_ROUTER", "osrm").lower()
    if qual == "reta": return _reta(a, b)
    chave_cache = (round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4), qual)   # ~11 m
    if chave_cache in _cache: return _cache[chave_cache]
    if not _pode_chamar(): return _reta(a, b)
    try:
        chave = os.getenv("GOOGLE_MAPS_API_KEY", "")
        r = _google(a, b, chave, post) if qual == "google" and chave else _osrm(a, b, get)
        if len(r["coords"]) < 2: raise ValueError("caminho vazio")
    except Exception:
        return _reta(a, b)   # falha não entra no cache: a próxima consulta tenta de novo
    if len(_cache) >= CACHE_MAX: _cache.pop(next(iter(_cache)))
    _cache[chave_cache] = r
    return r


def trechos_da_rota(rota, origem, destino):
    """[(nome, a, b)] dos trechos a pé de uma rota: até o embarque, cada troca com caminhada e do desembarque ao destino."""
    pt = lambda x: (x["lat"], x["lng"])
    out = [("ate_embarque", tuple(origem), pt(rota["embarque"]))]
    for n in range(1, len(rota["pernas"])):
        de, para = rota["pernas"][n - 1]["desembarque"], rota["pernas"][n]["embarque"]
        if de["stop_id"] != para["stop_id"]: out.append((f"troca_{n}", pt(de), pt(para)))
    out.append(("ate_destino", pt(rota["desembarque"]), tuple(destino)))
    return out


def com_caminhos_a_pe(rotas, origem, destino, limite=ROTAS_COM_CAMINHO, prazo_s=TIMEOUT_S + 0.5, **http):
    """Acrescenta `caminhos_a_pe` ({nome: {coords, metros, segundos, fonte, aproximado}}) às `limite` primeiras rotas.
    As chamadas saem em paralelo; o que não voltar no prazo vira reta aproximada. Não muda tempos nem a ordem."""
    pedidos = [(r, nome, a, b) for r in rotas[:limite] for nome, a, b in trechos_da_rota(r, origem, destino)]
    if not pedidos: return rotas
    with ThreadPoolExecutor(max_workers=min(8, len(pedidos))) as ex:
        futuros = [ex.submit(caminho_a_pe, a, b, **http) for _, _, a, b in pedidos]
        wait(futuros, timeout=prazo_s)
        for (r, nome, a, b), f in zip(pedidos, futuros):
            res = f.result() if f.done() and not f.exception() else _reta(a, b)
            r.setdefault("caminhos_a_pe", {})[nome] = res
    return rotas
