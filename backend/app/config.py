import os

# Pasta dos dados grandes (fora do Git). Local: data/ na raiz do repo. No Railway: DATA_DIR.
DATA_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "data"))
