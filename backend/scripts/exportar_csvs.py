"""Gera entregas/eventos.csv e entregas/decisoes.csv a partir do registro, nas colunas oficiais exatas
(docs/desafio/modelos-de-entrega/). decisoes.csv só tem eventos que uma pessoa decidiu.
Eventos do modo caos (demonstração) não entram. No deploy, o mesmo conteúdo sai em
GET /operador/exportar/eventos.csv e /operador/exportar/decisoes.csv (com login de operador).

Uso (de dentro de backend/): python -m scripts.exportar_csvs [--registro ../data/registro] [--saida ../entregas]
"""
import argparse, json, os
from app.entregas import DECISOES, EVENTOS, concordancia, csv_texto, selecionar
from app.registro import Registro


def exportar(reg: Registro, saida: str) -> tuple[int, int]:
    os.makedirs(saida, exist_ok=True)
    eventos, decisoes = selecionar(reg)
    for nome, colunas, linhas in (("eventos.csv", EVENTOS, eventos), ("decisoes.csv", DECISOES, decisoes)):
        with open(os.path.join(saida, nome), "w", newline="", encoding="utf-8") as f: f.write(csv_texto(colunas, linhas))
    return len(eventos), len(decisoes)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--registro", default=None)
    ap.add_argument("--saida", default=os.path.join(os.path.dirname(__file__), "..", "..", "entregas"))
    a = ap.parse_args()
    reg = Registro(a.registro)
    n_ev, n_dec = exportar(reg, a.saida)
    print(f"{n_ev} eventos e {n_dec} decisões em {a.saida}")
    print(json.dumps(concordancia(reg), ensure_ascii=False, indent=2))
