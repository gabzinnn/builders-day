# Estrutura de pastas

```
builders-day/
├── CLAUDE.md            regras gerais (comece por aqui)
├── README.md            README do time exigido pelo evento (a criar)
├── .env.example         lista das variáveis de ambiente, sem valores reais
├── .githooks/           hooks do Git versionados (ver gitflow.md)
├── docs/                regras e decisões
│   ├── desafio/         contexto completo do problema e do evento
│   └── frontend/        guia para quem faz a parte visual
├── frontend/            tudo o que roda no navegador
├── backend/             API, previsão, detector de eventos, agente de triagem
├── entregas/            os CSVs que o evento pede (a criar)
│   ├── previsoes-caso-principal.csv
│   ├── previsoes-caso-adicional.csv
│   ├── eventos.csv
│   └── decisoes.csv
└── data/                dados grandes baixados (fora do Git)

backend/modelo/modelo-previsao.pkl   modelo de previsão pronto, versionado (exceção registrada em D-004)
```

## Regras

- **Frontend não acessa dados nem IA direto.** Ele só fala com o backend pela API.
- **Chave de API de IA fica só no backend.** Nunca no frontend (veja [seguranca-lgpd.md](seguranca-lgpd.md)).
- **Dados grandes ficam em `data/`**, que está no `.gitignore`. O que o deploy precisa é baixado ou gerado no build, não versionado.
- **Script de uso único** (gerar CSV de entrega, treinar) fica em `backend/scripts/`.
- Não crie pasta nova na raiz sem perguntar ao Gabriel.

## Dentro de frontend/ e backend/

Stack em [decisoes.md](decisoes.md) (D-001). Organização inicial, que cresce só quando precisar:

```
frontend/                 Next.js (App Router)
├── app/
│   ├── page.tsx          tela do passageiro: linha, ponto, previsão, botão "Ouvir"
│   └── operador/         tela do operador: alertas, aceitar/rejeitar/ajustar (com login)
├── components/           componentes usados por mais de uma tela
└── lib/api.ts            único lugar que chama o backend

backend/                  FastAPI
├── app/
│   ├── main.py           cria a API, CORS, registra as rotas
│   ├── guards.py         login do operador e rate limit (ver seguranca-lgpd.md)
│   ├── routes/           um arquivo por assunto: previsao.py, eventos.py, triagem.py
│   ├── previsao/         lógica do Nível 1
│   ├── eventos/          detector por regras do Nível 2
│   └── triagem/          agente com Claude do Nível 3
├── migrations/           SQL do banco no Supabase, em ordem (001_..., 002_...), sempre com RLS
├── scripts/              gerar CSVs de entrega, pré-processar dados
├── tests/
└── requirements.txt
```

- Rota (`routes/`) só recebe, valida e responde. A conta fica em `previsao/`, `eventos/` ou `triagem/`.
- Arquivo pequeno e óbvio fora deste desenho, tudo bem. Pasta nova no primeiro nível de `app/` passa pelo Gabriel.
