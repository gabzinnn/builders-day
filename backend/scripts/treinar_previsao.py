"""Treina o modelo de previsão e grava em backend/modelo/modelo-previsao.pkl (versionado, D-004).

Antes: python -m scripts.baixar_dados --treino

Uso: python -m scripts.treinar_previsao [--dias 2026-11-07 2026-11-14 2026-11-21] [--saida ...]

1. Perfis: mediana do tempo de cada trecho ponto→ponto, com as chegadas de todos os dias.
2. Correção: para cada dia, treina com os outros, prevê pedidos montados naquele dia e mede
   o erro mediano por (estado do veículo, faixa de minutos). Assim a correção nunca vê a resposta
   do próprio dia. O GTFS processado fica em cache em data/gtfs-pontos.pkl.
"""
import argparse, collections, csv, gzip, os, pickle
import numpy as np
from app.config import DATA_DIR, MODELO
from app.previsao.modelo import Previsor, calibra, carrega_catalogo, carrega_gtfs, le_chegadas, treina, ts

RAIZ = DATA_DIR
OFICIAL = os.path.join(RAIZ, "oficial", "mobilidade")
HIST = os.path.join(OFICIAL, "historico")
INSTANTES = ["13:40", "13:50", "14:00", "14:10"]
MIN_AMOSTRAS = 30

ap = argparse.ArgumentParser()
ap.add_argument("--dias", nargs="+", default=["2026-11-07", "2026-11-14", "2026-11-21"])
ap.add_argument("--saida", default=MODELO)
a = ap.parse_args()

cache = os.path.join(RAIZ, "gtfs-pontos.pkl")
if os.path.exists(cache):
    gtfs = pickle.load(open(cache, "rb"))
else:
    gtfs = carrega_gtfs(os.path.join(OFICIAL, "referencias", "gtfs_schedule.zip"))
    pickle.dump(gtfs, open(cache, "wb"))
base = {"shapes": {s: g for s, (g, _) in gtfs.items()}, "pontos": {s: p for s, (_, p) in gtfs.items()}}
arq = lambda d: os.path.join(HIST, f"chegadas-observadas-{d}.csv.gz")

residuos = collections.defaultdict(list)
for dia in a.dias:
    outros = [d for d in a.dias if d != dia]
    if not outros: break
    p = Previsor({**base, "perfis": treina(gtfs, le_chegadas(map(arq, outros)))})
    Ts = [ts(f"{dia}T{h}:00Z") for h in INSTANTES]
    p.carrega_gps([os.path.join(HIST, f"gps-{dia}.jsonl.xz")], desde=min(Ts), ate=max(Ts))
    reais = collections.defaultdict(list)
    for r in csv.DictReader(gzip.open(arq(dia), "rt", encoding="utf-8")):
        reais[(r["id_veiculo"], r["stop_id"])].append(ts(r["chegada_observada"]))
    for v in reais.values(): v.sort()
    for k, v in calibra(p, reais, Ts).items(): residuos[k].extend(v)
    print(f"calibração {dia}: {sum(map(len, residuos.values()))} resíduos acumulados")

def melhor_deslocamento(r):
    """Deslocamento que põe mais resíduos dentro de ±2 min (é a nota). A mediana perde quando a
    distribuição tem dois picos, como no terminal: ou o ônibus sai já, ou espera."""
    r = np.sort(r); c = np.arange(-900, 901, 10)
    dentro = np.searchsorted(r, c + 120, "right") - np.searchsorted(r, c - 120, "left")
    return float(c[np.argmax(dentro - 1e-9 * np.abs(c))])   # empate: o menor deslocamento


correcao = {k: melhor_deslocamento(v) for k, v in residuos.items() if len(v) >= MIN_AMOSTRAS}
modelo = {**base, "perfis": treina(gtfs, le_chegadas(map(arq, a.dias))), "correcao": correcao,
          "catalogo": carrega_catalogo(os.path.join(OFICIAL, "referencias", "gtfs_schedule.zip"))}
pickle.dump(modelo, open(a.saida, "wb"))
for est in ("terminal", "parado", "andando"):
    print(est, " ".join(f"{f}:{correcao[(est, f)]:+.0f}s" for f in range(26) if (est, f) in correcao))
print(f"{len(modelo['perfis'])} traçados, treinado em {a.dias} -> {a.saida}")
