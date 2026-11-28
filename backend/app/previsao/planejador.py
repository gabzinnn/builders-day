"""Planejador origem → destino com até MAX_TROCAS trocas (busca por rodadas, no estilo RAPTOR, sobre os traçados do GTFS).

Por que existe: o planejador antigo só montava uma rota se já houvesse, agora, um ônibus visível chegando a cada ponto de
embarque. Em viagem longa (Barra → Zona Sul, ~1 h) o ônibus da segunda perna ainda nem saiu, então a rota sumia.

Como funciona:
1. Rodada k = viagens com k ônibus. Em cada rodada, cada traçado é percorrido na ordem dos pontos: embarca no ponto onde a
   pessoa chega mais cedo (+ espera esperada) e calcula a chegada aos pontos seguintes pelo tempo típico do trecho (Nível 1).
2. Entre rodadas, a pessoa pode andar até RAIO_TROCA m para outro ponto (baldeação a pé).
3. Espera esperada = metade do intervalo entre ônibus, medido pelo GPS de agora: duração da volta ÷ ônibus da linha no ar.
   Linha com menos de 2 ônibus no ar não entra por estimativa (só se houver ônibus real a caminho).
4. Depois de achar o caminho, cada perna é refeita com a previsão do Nível 1 para o ônibus real que chega a tempo; se não há
   ônibus visível, a perna fica `estimado: true` (pela frequência).
5. Alternativas: roda de novo proibindo a linha mais longa da melhor rota, até ter `limite` rotas.
Ranking: tempo porta a porta + PENALIDADE_TROCA por troca. Só ônibus municipal: o GTFS da SMTR não traz BRT nem metrô.
"""
import collections
import math

from app.previsao.baldeacao import veiculos_por_shape
from app.previsao.modelo import iso, ts
from app.previsao.rotas import CAMINHADA_MS, MARGEM_EMBARQUE_S, RAIO_DESTINO, RAIO_ORIGEM, indice, paradas_perto, trecho

MAX_TROCAS = 1            # a tela e o Bora desenham até duas pernas; o algoritmo aceita mais
RAIO_TROCA = 300          # m a pé entre o ponto onde desce e o ponto onde embarca
FOLGA_TROCA_S = 60       # na troca, o 2º ônibus tem de chegar 1 min depois da pessoa (as duas previsões erram ±2 min)
PENALIDADE_TROCA_S = 300  # uma troca "custa" 5 min no ranking (incerteza e esforço)
INTERVALO_MIN, INTERVALO_MAX = 240, 2400   # s: intervalo estimado fica entre 4 e 40 min
TENTATIVAS = 8


def _rede(p):
    """Por traçado: pontos, tempo típico acumulado e linha. Por ponto: traçados que passam. Calculado uma vez."""
    if getattr(p, "_rede", None) is None:
        ix = indice(p)
        tracados, por_ponto = {}, collections.defaultdict(list)
        for s, pts in p.pontos.items():
            if s not in ix["shape"] or s not in p.perfis: continue
            ids = [sid for sid, _ in pts]
            tracados[s] = (ids, [float(a) for a in p.perfis[s][1]], ix["shape"][s][0])
            for i, sid in enumerate(ids): por_ponto[sid].append((s, i))
        p._rede = (tracados, por_ponto)
    return p._rede


def _vizinhas(p, sid):
    """[(stop_id, metros)] a até RAIO_TROCA m (ele mesmo primeiro). Grade de células de RAIO_TROCA m, montada uma vez."""

    ix = indice(p)
    if "grade_troca" not in ix:
        xs, ys = ix["x"].tolist(), ix["y"].tolist()
        grade = collections.defaultdict(list)
        for i, (x, y) in enumerate(zip(xs, ys)): grade[(int(x // RAIO_TROCA), int(y // RAIO_TROCA))].append(i)
        ix["grade_troca"], ix["pos_troca"], ix["viz_troca"], ix["xy_troca"] = grade, {s: i for i, s in enumerate(ix["ids"])}, {}, (xs, ys)
    if sid not in ix["viz_troca"]:
        xs, ys = ix["xy_troca"]; i = ix["pos_troca"][sid]; cx, cy = int(xs[i] // RAIO_TROCA), int(ys[i] // RAIO_TROCA)
        perto = [(ix["ids"][j], m) for gx in (cx - 1, cx, cx + 1) for gy in (cy - 1, cy, cy + 1) for j in ix["grade_troca"].get((gx, gy), ())
                 if j != i and (m := math.hypot(xs[j] - xs[i], ys[j] - ys[i])) <= RAIO_TROCA]
        ix["viz_troca"][sid] = [(sid, 0.0)] + sorted(perto, key=lambda a: a[1])
    return ix["viz_troca"][sid]


def _intervalos(p, T, tracados, por_shape):
    """{linha: (intervalo esperado em s, ônibus no ar)} = soma das durações dos traçados da linha ÷ ônibus da linha no ar agora."""
    volta, n = collections.defaultdict(float), collections.Counter()
    for s, (_, acum, serv) in tracados.items():
        volta[serv] += acum[-1]; n[serv] += len(por_shape.get(s, ()))
    return {serv: (min(max(volta[serv] / n[serv], INTERVALO_MIN), INTERVALO_MAX), n[serv]) for serv in volta if n[serv] >= 1}


def _busca(p, perto_o, perto_d, T, tracados, por_ponto, intervalo, proibidas, max_trocas):
    """Rodadas estilo RAPTOR com tempos esperados. Devolve a melhor chegada ao destino em cada rodada, com o caminho."""
    a_pe = {sid: (T + m / CAMINHADA_MS, None) for sid, m in perto_o.items()}   # ponto -> (instante, de onde veio)
    melhor = {}            # ponto -> melhor chegada em qualquer rodada (poda)
    achados = []
    for k in range(max_trocas + 1):
        de_onibus = {}     # ponto -> (instante, (traçado, i, j, rótulo de embarque))
        for s in {s for sid in a_pe for s, _ in por_ponto.get(sid, ())}:
            ids, acum, serv = tracados[s]
            if serv in proibidas or serv not in intervalo: continue
            espera = intervalo[serv][0] / 2
            emb = None     # (instante de partida "zerado" no início do traçado, i)
            for j, sid in enumerate(ids):
                if emb is not None:
                    t = emb[0] + acum[j]
                    if t < melhor.get(sid, 1e18) and t < de_onibus.get(sid, (1e18,))[0]:
                        de_onibus[sid] = (t, (s, emb[1], j, a_pe[ids[emb[1]]]))
                if sid in a_pe and not (a_pe[sid][1] and tracados[a_pe[sid][1][2][1][0]][2] == serv):   # não troca para a mesma linha
                    zero = a_pe[sid][0] + espera - acum[j]
                    if emb is None or zero < emb[0]: emb = (zero, j)
        for sid, (t, _) in de_onibus.items(): melhor[sid] = min(melhor.get(sid, 1e18), t)
        fim = [(t + perto_d[sid] / CAMINHADA_MS, sid) for sid, (t, _) in de_onibus.items() if sid in perto_d]
        if fim:
            t, sid = min(fim)
            achados.append((t, sid, de_onibus[sid]))
        a_pe = {}
        for sid, (t, cam) in de_onibus.items():
            for y, m in _vizinhas(p, sid):
                ty = t + m / CAMINHADA_MS
                if ty < a_pe.get(y, (1e18,))[0]: a_pe[y] = (ty, (sid, m, (t, cam)))
    return achados


def _pernas(rotulo):
    """Desfaz o caminho: [(traçado, i, j, metros a pé antes de embarcar)] da primeira à última perna."""
    pernas = []
    _, (s, i, j, emb) = rotulo
    while True:
        t_pe, veio = emb
        metros = veio[1] if veio else None
        pernas.append((s, i, j, metros))
        if veio is None: break
        _, (s, i, j, emb) = veio[2]
    return pernas[::-1]


def planejar_rotas(p, origem, destino, T, limite=8, max_trocas=MAX_TROCAS, raio_origem=RAIO_ORIGEM, raio_destino=RAIO_DESTINO):
    """Rotas de `origem` a `destino` (lat, lng) em T, da melhor (porta a porta + troca) para a pior. Formato de /previsao/rotas."""
    ix = indice(p)
    tracados, por_ponto = _rede(p)
    from app.previsao.a_pe import paradas_a_pe   # andando pelas ruas, não em linha reta (não atravessa a baía)
    perto_o = dict(paradas_a_pe(p, *origem, raio_origem))
    perto_d = dict(paradas_a_pe(p, *destino, raio_destino))
    if not perto_o or not perto_d: return []
    por_shape = veiculos_por_shape(p, T)
    intervalo = _intervalos(p, T, tracados, por_shape)
    nomes = p.catalogo["nomes"]
    cache = {}

    def preve(v, sid, s):
        if (v, sid) not in cache:
            pos = p.posicao(v, T)
            t = p.preve(v, sid, T) if pos is not None and pos[0] == s else None
            cache[(v, sid)] = None if t is None else float(t)
        return cache[(v, sid)]

    def parada(sid, metros):
        lat, lng = ix["coords"][sid]
        return {"stop_id": sid, "nome": nomes.get(sid, sid), "lat": lat, "lng": lng, "metros": round(metros)}

    def onibus_da_perna(s, i, j, chega, n):
        """Até n ônibus reais que chegam ao embarque depois de `chega`; se nenhum, um estimado pela frequência."""
        ids, acum, serv = tracados[s]
        out = []
        for t, v in sorted((t, v) for v in por_shape.get(s, ()) if (t := preve(v, ids[i], s)) is not None and t >= chega):
            if preve(v, ids[j], s) is None: continue
            # tempo no ônibus = viagem típica com o trânsito de agora entre os dois pontos. A previsão de chegada ao
            # desembarque, sozinha, tem a correção por estado de outra faixa de minutos e podia encolher a viagem (2 min para 2,4 km).
            pos = p.posicao(v, T); dist = p.pontos[s]
            ida = p.bruta(s, pos[1], dist[j][1], T)[0] - p.bruta(s, pos[1], dist[i][1], T)[0]
            t_fim = max(preve(v, ids[j], s), t + float(ida))   # nunca antes da viagem típica a partir do embarque
            gps = p.posicao_gps(v, T)
            out.append({"id_veiculo": v, **({"lat": gps[0], "lng": gps[1]} if gps else {}), "chega_embarque": iso(t),
                        "minutos_ate_embarque": round((t - T) / 60, 1), "chega_destino": iso(t_fim), "minutos_no_onibus": round((t_fim - t) / 60, 1),
                        **({"intervalo_tipico_min": round(intervalo[serv][0] / 60)} if serv in intervalo else {}), "_t": (t, t_fim)})
            if len(out) >= n: break
        if not out and intervalo.get(serv, (0, 0))[1] >= 2:   # com um ônibus só, não há "o próximo" para estimar
            t = chega + intervalo[serv][0] / 2; t_fim = t + acum[j] - acum[i]
            out.append({"id_veiculo": "", "estimado": True, "intervalo_min": round(intervalo[serv][0] / 60), "chega_embarque": iso(t),
                        "minutos_ate_embarque": round((t - T) / 60, 1), "chega_destino": iso(t_fim), "minutos_no_onibus": round((t_fim - t) / 60, 1),
                        "_t": (t, t_fim)})
        return out

    def monta(caminho, sid_fim):
        """Refaz o caminho com os ônibus reais (ou estimados) e devolve a rota no formato da API, ou None."""
        pernas, chega, caminhada, espera_troca, metros_troca = [], None, 0.0, 0.0, 0.0
        for n, (s, i, j, metros) in enumerate(caminho):
            ids, _, serv = tracados[s]
            if n == 0:
                m = perto_o[ids[i]]; chega = T + m / CAMINHADA_MS - MARGEM_EMBARQUE_S
            else:
                m = metros; chega = chega + m / CAMINHADA_MS + FOLGA_TROCA_S; metros_troca += m
            caminhada += m
            onibus = onibus_da_perna(s, i, j, chega, 3 if n == 0 else 1)
            if not onibus: return None
            t_emb, t_fim = onibus[0]["_t"]
            if n > 0: espera_troca += max(0.0, t_emb - (chega - FOLGA_TROCA_S))   # espera conta da chegada real ao ponto
            dist = [d for _, d in p.pontos[s]]
            pernas.append({"servico": serv, "destino": ix["shape"][s][1], "shape_id": s,
                           "embarque": parada(ids[i], m), "desembarque": parada(ids[j], perto_d[ids[j]] if n == len(caminho) - 1 else 0),
                           "trecho": trecho(p.shapes[s], dist[i], dist[j]), "onibus": onibus})
            chega = t_fim
        caminhada += perto_d[sid_fim]
        total = chega + perto_d[sid_fim] / CAMINHADA_MS - T
        for perna in pernas:
            for o in perna["onibus"]: o.pop("_t", None)
        if len(pernas) == 1:
            for o in pernas[0]["onibus"]: o["minutos_total"] = round(float(ts(o["chega_destino"]) + perto_d[sid_fim] / CAMINHADA_MS - T) / 60, 1)
        a, z = pernas[0], pernas[-1]
        rota = {"trocas": len(pernas) - 1, "servico": " + ".join(x["servico"] for x in pernas), "destino": z["destino"],
                "shape_id": "+".join(x["shape_id"] for x in pernas), "embarque": a["embarque"], "desembarque": z["desembarque"],
                "caminhada_m": round(caminhada), "minutos_total": round(float(total) / 60, 1),
                "trecho": [pt for x in pernas for pt in x["trecho"]], "onibus": a["onibus"], "pernas": pernas}
        if len(pernas) > 1: rota["troca"] = {"metros": round(metros_troca), "espera_min": round(espera_troca / 60, 1)}
        rota["explicacao"] = explica(rota)
        return rota

    rotas, vistas, proibidas = [], set(), set()
    for _ in range(TENTATIVAS):
        achados = _busca(p, perto_o, perto_d, T, tracados, por_ponto, intervalo, proibidas, max_trocas)
        if not achados: break
        novas = 0
        for _, sid_fim, rotulo in achados:
            caminho = _pernas(rotulo)
            chave = tuple(tracados[s][2] for s, *_ in caminho)
            if chave in vistas: continue
            vistas.add(chave)
            rota = monta(caminho, sid_fim)
            if rota: rotas.append(rota); novas += 1
        # proíbe a linha da perna mais longa da melhor rota desta rodada, para a próxima busca achar outra
        _, sid_fim, rotulo = min(achados, key=lambda a: a[0])
        s, i, j, _ = max(_pernas(rotulo), key=lambda x: tracados[x[0]][1][x[2]] - tracados[x[0]][1][x[1]])
        proibidas.add(tracados[s][2])
        if len(rotas) >= limite: break
    rotas.sort(key=lambda r: r["minutos_total"] * 60 + PENALIDADE_TROCA_S * r["trocas"])
    return rotas[:limite]


def explica(r):
    """A rota em linguagem simples, para a tela ler em voz alta e o Bora repetir."""
    partes = []
    for n, x in enumerate(r["pernas"]):
        o = x["onibus"][0]
        if n == 0: espera = o["minutos_ate_embarque"]
        else: ant = r["pernas"][n - 1]["onibus"][0]; espera = o["minutos_ate_embarque"] - ant["minutos_ate_embarque"] - ant["minutos_no_onibus"]
        quando = (f"passa um a cada ~{o['intervalo_min']} min, espera estimada de ~{max(1, round(espera))} min" if o.get("estimado")
                  else f"{'o próximo chega em' if n == 0 else 'espera de'} ~{max(1, round(espera))} min, pelo GPS")
        if n == 0: partes.append(f"Ande {x['embarque']['metros']} m até o ponto {x['embarque']['nome']} e pegue o {x['servico']} ({quando}).")
        else:
            a_pe = f"ande {x['embarque']['metros']} m até o ponto {x['embarque']['nome']}" if x["embarque"]["metros"] else "no mesmo ponto"
            partes.append(f"Desça em {r['pernas'][n - 1]['desembarque']['nome']}, {a_pe} e pegue o {x['servico']} ({quando}).")
        partes.append(f"São ~{round(o['minutos_no_onibus'])} min no ônibus.")
    partes.append(f"Desça em {r['desembarque']['nome']} e ande {r['desembarque']['metros']} m. Total: ~{round(r['minutos_total'])} min.")
    return " ".join(partes)
