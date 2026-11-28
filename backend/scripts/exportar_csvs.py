"""Gera entregas/eventos.csv e entregas/decisoes.csv a partir do registro, nas colunas oficiais exatas
(docs/desafio/modelos-de-entrega/). decisoes.csv só tem eventos que uma pessoa decidiu.
Eventos do modo caos (demonstração) não entram.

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
    # Eventos provocados pelo modo caos são demonstração: ficam fora das entregas.
    eventos = sorted((e for e in reg.eventos.values() if not e.get("caos")), key=lambda e: e["detectado_em"])
    validos = {e["id_evento"] for e in eventos}
    decisoes = sorted((d for d in reg.decisoes.values() if d["id_evento"] in validos), key=lambda d: d["decidido_em"])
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
