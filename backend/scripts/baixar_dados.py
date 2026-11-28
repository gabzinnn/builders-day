"""Baixa os dados oficiais para DATA_DIR/oficial/mobilidade.

Sem argumentos: só o GPS do replay (é o que o build do Railway precisa; o modelo vem pronto, D-004).
Com --treino: também o GTFS e o histórico, para rodar scripts/treinar_previsao.py. Fixado no commit 40ac37f do repositório
oficial e conferido pelo SHA-256 publicado em mobilidade/ARQUIVOS.md.
"""
import hashlib, os, sys, urllib.request
from app.config import DATA_DIR

BASE = "https://raw.githubusercontent.com/jucmaluco/builders-day-rio/40ac37f/mobilidade/"
REPLAY = {"caso-principal/gps-sabado-a.jsonl.xz": "8c0655dfe841b02d2eff0080bbbe4c4cb4798f4ad46de1b06fc9737a16de0aef"}
TREINO = {
    "referencias/gtfs_schedule.zip": "a99f925460e7628b6eeecb9952430542c06b3e2800afa8ba7f9765fd2e6f26f1",
    "historico/gps-2026-11-07.jsonl.xz": "497f9b3b808b51b15cfb89e15b8cfd18527c52e983ecb7d58ef6b89c83fb7791",
    "historico/gps-2026-11-14.jsonl.xz": "cd72021f1c592ad5f4d061ffb6a1c0045da8a9204cb429f8eccc6e3f7bc82aae",
    "historico/gps-2026-11-21.jsonl.xz": "9508e348a320bb05ba73cd47b373ef94f89abfe5489e488a2c89f3a5bb9e9869",
    "historico/chegadas-observadas-2026-11-07.csv.gz": "690e54aa6962d8a6415d9b4525ef434cef8d9719597d02fdddd59a0f074c9391",
    "historico/chegadas-observadas-2026-11-14.csv.gz": "31fca1b73d5340d2e816daed2c48da058195e5ee55bc49687d20ce877d82a9f0",
    "historico/chegadas-observadas-2026-11-21.csv.gz": "290d8ed8e3bbbbfc110246908de3c0e6c44f76b6e788f60a9bcb37f42fea00b0",
}

ARQUIVOS = {**REPLAY, **TREINO} if "--treino" in sys.argv else REPLAY

for nome, sha in ARQUIVOS.items():
    destino = os.path.join(DATA_DIR, "oficial", "mobilidade", nome)
    if os.path.exists(destino) and hashlib.sha256(open(destino, "rb").read()).hexdigest() == sha: continue
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    dados = urllib.request.urlopen(BASE + nome, timeout=120).read()
    if hashlib.sha256(dados).hexdigest() != sha: raise SystemExit(f"SHA-256 não confere: {nome}")
    open(destino, "wb").write(dados)
    print("baixado", nome, len(dados) // 1024, "kB")
