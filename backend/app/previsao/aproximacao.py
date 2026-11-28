"""Linhas que mais aproximam a pessoa do destino, mesmo sem rota "porta a porta".

Por que existe: o planejador só devolve rota quando há ponto a até RAIO_ORIGEM m da origem e a até RAIO_DESTINO m do destino.
Com um destino grande (Ilha do Fundão) ou mal servido, a lista fica vazia e a tela "por linha" abria numa linha qualquer.
Aqui, para cada linha que passa perto da origem, acha o ponto do trajeto (depois do embarque) mais perto do destino e estima
andar + ônibus. Sem espera: é a frequência que decide, e a tela de chegadas mostra o ônibus real quando a pessoa escolhe.
Trechos a pé são em linha reta a CAMINHADA_MS (estimativa; não há motor de rotas de rua).
"""
import numpy as np

from app.previsao.baldeacao import veiculos_por_shape
from app.previsao.modelo import xy
from app.previsao.planejador import _rede
from app.previsao.rotas import CAMINHADA_MS, indice

RAIO_EMBARQUE = 1000      # m que a pessoa aceita andar até o ponto, aqui um pouco mais que no planejador
MAX_A_PE_DESTINO = 2500   # m: deixar mais longe que isso não ajuda; aí a resposta é a rota com troca


def _min(m): return round(m / CAMINHADA_MS / 60, 1)


def linhas_perto(p, origem, destino, T, limite=6):
    ix = indice(p)
    tracados, _ = _rede(p)
    pos = ix.setdefault("pos", {s: i for i, s in enumerate(ix["ids"])})
    from app.previsao.a_pe import paradas_a_pe   # pelas ruas: ponto do outro lado da água não conta como perto
    def a_pe(lugar, raio):
        d = np.full(len(ix["ids"]), np.inf)
        for sid, m in paradas_a_pe(p, *lugar, raio): d[pos[sid]] = m
        return d
    d_o, d_d = a_pe(origem, RAIO_EMBARQUE), a_pe(destino, MAX_A_PE_DESTINO)
    reta = float(np.hypot(*(np.subtract(xy(*origem), xy(*destino)))))
    por_shape = veiculos_por_shape(p, T)
    nomes = p.catalogo["nomes"]

    melhores = {}
    for s, (ids, acum, serv) in tracados.items():
        k = [pos[sid] for sid in ids]
        do, dd = d_o[k], d_d[k]
        if do.min() > RAIO_EMBARQUE: continue
        # para cada embarque possível, o ponto seguinte mais perto do destino (mínimo do sufixo)
        suf = np.minimum.accumulate(dd[::-1])[::-1]
        arg = [0] * len(ids); m = None
        for j in range(len(ids) - 1, -1, -1):
            if m is None or dd[j] <= dd[m]: m = j
            arg[j] = m
        melhor = None
        for i in range(len(ids) - 1):
            if do[i] > RAIO_EMBARQUE: continue
            j = arg[i + 1]
            custo = do[i] / CAMINHADA_MS + (acum[j] - acum[i]) + suf[i + 1] / CAMINHADA_MS
            if melhor is None or custo < melhor[0]: melhor = (custo, i, j)
        if melhor is None: continue
        custo, i, j = melhor
        if dd[j] >= 0.7 * reta or dd[j] > MAX_A_PE_DESTINO: continue   # quase não aproxima, ou deixa longe demais: não sugere
        n = len(por_shape.get(s, ()))
        chave = (n == 0, float(custo))
        if serv in melhores and melhores[serv][0] <= chave: continue
        ponto = lambda sid, metros: {"stop_id": sid, "nome": nomes.get(sid, sid), "lat": ix["coords"][sid][0], "lng": ix["coords"][sid][1],
                                     "metros": round(float(metros)), "minutos_a_pe": _min(float(metros))}
        melhores[serv] = (chave, {"servico": serv, "shape_id": s, "destino": ix["shape"][s][1], "embarque": ponto(ids[i], do[i]),
                                  "desembarque": ponto(ids[j], dd[j]), "minutos_no_onibus": round(float(acum[j] - acum[i]) / 60, 1),
                                  "minutos_sem_espera": round(float(custo) / 60, 1), "onibus_no_ar": n})
    return [v for _, v in sorted(melhores.values(), key=lambda x: x[0])][:limite]
