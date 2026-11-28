"""Gera backend/modelo/frequencias.json: a programação de cada traçado (shape_id) no GTFS estático oficial.

Uso: python -m scripts.gerar_frequencias   (precisa do GTFS: python -m scripts.baixar_dados --treino)

O GTFS do Rio é por frequência (frequencies.txt): cada viagem-modelo diz "de tal hora a tal hora, um ônibus
a cada N segundos". O detector de "viagem que não saiu" compara isso com as saídas vistas no GPS.
Formato: {"S": {shape_id: [[inicio_s, fim_s, intervalo_s], ...]}, "U": ..., "D": ...}, horários em segundos
desde a meia-noite na hora do Rio (podem passar de 24h, como no GTFS). S = sábado, U = dia útil, D = domingo.
Só entram os traçados que o modelo conhece (os que têm pontos).
"""
import collections, csv, io, json, os, pickle, zipfile
from app.config import DATA_DIR, MODELO

GTFS = os.path.join(DATA_DIR, "oficial", "mobilidade", "referencias", "gtfs_schedule.zip")
SAIDA = os.path.join(os.path.dirname(MODELO), "frequencias.json")
DIAS = {"S_REG": "S", "U_REG": "U", "D_REG": "D"}


def seg(h):
    a, b, c = (int(x) for x in h.split(":"))
    return a * 3600 + b * 60 + c


def gera(gtfs, shapes_validos):
    z = zipfile.ZipFile(gtfs)
    rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), "utf-8-sig"))
    viagem = {r["trip_id"]: (DIAS.get(r["service_id"]), r["shape_id"]) for r in rd("trips.txt")}
    out = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in rd("frequencies.txt"):
        dia, s = viagem.get(r["trip_id"], (None, None))
        if dia and s in shapes_validos:
            out[dia][s].add((seg(r["start_time"]), seg(r["end_time"]), int(r["headway_secs"])))
    return {d: {s: sorted(f) for s, f in sorted(v.items())} for d, v in sorted(out.items())}


if __name__ == "__main__":
    with open(MODELO, "rb") as f: modelo = pickle.load(f)
    dados = gera(GTFS, set(modelo["pontos"]))
    with open(SAIDA, "w") as f: json.dump(dados, f, separators=(",", ":"))
    print("gravado", SAIDA, {d: len(v) for d, v in dados.items()}, os.path.getsize(SAIDA) // 1024, "kB")
