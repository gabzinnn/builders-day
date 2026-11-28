import os

# Pasta dos dados grandes (fora do Git). Local: data/ na raiz do repo. No Railway: DATA_DIR.
DATA_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "data"))

# Modelo de previsão pronto, versionado (D-004). Regerar com scripts/treinar_previsao.py e commitar junto.
MODELO = os.path.join(os.path.dirname(__file__), "..", "modelo", "modelo-previsao.pkl")
