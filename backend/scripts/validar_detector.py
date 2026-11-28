"""Roda o detector nos 5 exemplos oficiais e compara com a tabela "Intervalos observados" de cada guia.md.

Uso (de dentro de backend/): python -m scripts.validar_detector
Usa o modelo versionado (D-004) e os exemplos em data/oficial (ver backend/README.md).
"""
import collections, os, pickle
import numpy as np
from app.config import DATA_DIR, MODELO
from app.eventos.passagens import Passagens
from app.eventos.regras import Detector, hora_rio
from app.previsao.modelo import Previsor, ts

EXEMPLOS = ["629", "557", "483", "867", "863"]
INICIO, FIM, PASSO = "2026-11-21T13:00:00Z", "2026-11-21T14:30:00Z", 30

modelo = pickle.load(open(MODELO, "rb"))
shapes, pontos, nomes = modelo["shapes"], modelo["pontos"], modelo["catalogo"]["nomes"]

for linha in EXEMPLOS:
    pasta = os.path.join(DATA_DIR, "oficial", "mobilidade", "exemplos", f"linha-{linha}")
    prev = Previsor(modelo)
    prev.carrega_gps([os.path.join(pasta, "gps.jsonl.gz")])
    det = Detector(Passagens(shapes, pontos, prev.gps, prev.servico), nomes, previsor=prev)
    for T in range(int(ts(INICIO)), int(ts(FIM)) + 1, PASSO): det.avancar(T)

    print(f"\n## Linha {linha}  (mesma medida do guia: ponto com mais passagens de cada sentido)")
    print("| Traçado | Passagens | Mediana | Comboios < 2 min | Buracos > 2× mediana | Maior intervalo |")
    por_shape = collections.defaultdict(list)
    for (s, sid), lista in det.p.no_ponto.items(): por_shape[s].append((len(lista), sid, lista))
    for s, cands in sorted(por_shape.items()):
        n, sid, lista = max(cands)
        if n < 3: continue
        t = np.array([x for x, _ in lista]); iv = np.diff(t); med = np.median(iv); k = int(np.argmax(iv))
        print(f"| {s} | {n} | {med / 60:.1f} min | {(iv < 120).sum()} | {(iv > 2 * med).sum()} | "
              f"{iv[k] / 60:.1f} min, às {hora_rio(t[k])} |")
    tipos = collections.Counter(e.tipo for e in det.eventos.values())
    print(f"Eventos ao vivo (tick de {PASSO} s): {dict(tipos)}")
    for e in list(det.eventos.values())[:4]: print(f"  {e.id_evento} {e.tipo} {e.detectado_em} conf {e.confianca}: {e.descricao}")
