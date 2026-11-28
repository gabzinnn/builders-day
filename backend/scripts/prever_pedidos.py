"""Preenche um arquivo de pedidos de previsão.

Uso: python -m scripts.prever_pedidos --modelo M.pkl --gps G1 [G2 ...] --pedidos P.csv --saida S.csv
Saída: feita_em,id_veiculo,stop_id,chegada_prevista (UTC com Z; ids como texto).
"""
import argparse, csv
from app.previsao.modelo import Previsor, ts, iso

ap = argparse.ArgumentParser()
ap.add_argument("--modelo", required=True); ap.add_argument("--gps", nargs="+", required=True)
ap.add_argument("--pedidos", required=True); ap.add_argument("--saida", required=True)
a = ap.parse_args()

pedidos = list(csv.DictReader(open(a.pedidos, encoding="utf-8-sig")))
Ts = [ts(p["feita_em"]) for p in pedidos]
prev = Previsor(a.modelo)
prev.carrega_gps(a.gps, desde=min(Ts), ate=max(Ts))
vazias = 0
with open(a.saida, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["feita_em", "id_veiculo", "stop_id", "chegada_prevista"])
    for p, T in zip(pedidos, Ts):
        t = prev.preve(p["id_veiculo"], p["stop_id"], T)
        if t is None: vazias += 1
        w.writerow([p["feita_em"], p["id_veiculo"], p["stop_id"], iso(t) if t else ""])
print(f"{len(pedidos)} pedidos, {vazias} sem previsão -> {a.saida}")
