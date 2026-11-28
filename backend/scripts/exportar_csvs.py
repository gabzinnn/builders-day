"""Gera entregas/eventos.csv e entregas/decisoes.csv a partir do registro, nas colunas oficiais exatas
(docs/desafio/modelos-de-entrega/). decisoes.csv só tem eventos que uma pessoa decidiu.

Uso (de dentro de backend/): python -m scripts.exportar_csvs [--registro ../data/registro] [--saida ../entregas]
"""
import argparse, csv, os
from app.registro import Registro

EVENTOS = ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id", "descricao", "evidencia",
           "confianca", "modelo_detector"]
DECISOES = ["id_evento", "avaliado_em", "modelo_triagem", "confianca_triagem", "recomendacao", "texto_sugerido",
            "justificativa", "decisao_humana", "operador", "decidido_em", "texto_final"]


def exportar(reg: Registro, saida: str) -> tuple[int, int]:
    os.makedirs(saida, exist_ok=True)
    eventos = sorted(reg.eventos.values(), key=lambda e: e["detectado_em"])
    decisoes = sorted(reg.decisoes.values(), key=lambda d: d["decidido_em"])
    for nome, colunas, linhas in (("eventos.csv", EVENTOS, eventos), ("decisoes.csv", DECISOES, decisoes)):
        with open(os.path.join(saida, nome), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=colunas, extrasaction="ignore")
            w.writeheader(); w.writerows(linhas)
    return len(eventos), len(decisoes)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--registro", default=None)
    ap.add_argument("--saida", default=os.path.join(os.path.dirname(__file__), "..", "..", "entregas"))
    a = ap.parse_args()
    n_ev, n_dec = exportar(Registro(a.registro), a.saida)
    print(f"{n_ev} eventos e {n_dec} decisões em {a.saida}")
