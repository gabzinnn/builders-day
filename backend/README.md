# backend

API, previsão de chegada, detector de eventos e agente de triagem.

Stack: Python 3.12 + FastAPI, deploy no Railway. Ver [../docs/decisoes.md](../docs/decisoes.md) e [../docs/estrutura-de-pastas.md](../docs/estrutura-de-pastas.md).

## Rodar local

Os dados oficiais ficam em `../data/oficial/` (fora do Git):

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/jucmaluco/builders-day-rio.git ../data/oficial
git -C ../data/oficial sparse-checkout set mobilidade
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
.venv/bin/python -m scripts.treinar_previsao          # gera ../data/modelo-previsao.pkl
.venv/bin/uvicorn app.main:app --reload
```

## Previsão (Nível 1)

- `GET /` estado e horário simulado do replay (UTC).
- `GET /previsao?id_veiculo=SA-02828&stop_id=1014O00094C0&feita_em=2026-01-03T14:10:00Z` quando o veículo chega ao ponto. Sem `feita_em`, usa o horário simulado.
- `GET /previsao/ponto?stop_id=1014O00094C0` próximos veículos no ponto (até 30 min).

Gerar os CSVs de entrega:

```bash
M=../data/oficial/mobilidade
.venv/bin/python -m scripts.prever_pedidos --modelo ../data/modelo-previsao.pkl \
  --gps $M/caso-principal/gps-sabado-a.jsonl.xz $M/caso-principal/gps-sabado-b.jsonl.xz \
  --pedidos $M/caso-principal/pedidos-de-previsao.csv --saida ../entregas/previsoes-caso-principal.csv
```

Validar: `python3 $M/scripts/avaliar_previsao.py --previsoes ... --pedidos ... --chegadas ...`. Resultados em D-003.
Teste: `.venv/bin/python -m pytest -q tests`.

## Deploy no Railway

`railway.json` define o build e o start. No build, `scripts/baixar_dados.py` baixa do repositório oficial só os arquivos necessários (commit fixo, SHA-256 conferido) e `scripts/treinar_previsao.py` treina o modelo (~2 min). Nada de `data/` entra no Git.

No serviço: **Root Directory** `backend`, e as variáveis `DATA_DIR=dados` e `FRONTEND_URL=<url da Vercel>`.
