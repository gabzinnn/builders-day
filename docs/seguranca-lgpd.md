# Segurança e LGPD

## Por que isso importa aqui

Os dados do desafio não têm passageiros, motoristas nem placas. Mesmo assim o sistema tem duas coisas sensíveis:

- **Chaves de API** (modelos de IA, banco). Se vazarem, alguém gasta no nosso nome.
- **Dados do operador** (nome de quem decidiu cada alerta, registrado em `decisoes.csv`). Nome é dado pessoal pela LGPD.

## Segredos

- Segredo vive em **variável de ambiente** (`.env` local, painel do provedor no deploy). Nunca no código.
- O `.env` está no `.gitignore`. O `.env.example` lista os nomes, **sem valores**.
- **Nenhum segredo no frontend.** Tudo o que vai para o navegador é público, inclusive variáveis `NEXT_PUBLIC_*`.
- Vazou uma chave? Revogue no painel do provedor na hora e gere outra. Apagar o commit não basta.

## Guards nos endpoints

Todo endpoint do backend tem um guard: uma checagem que roda **antes** do código do endpoint e barra quem não pode entrar.

| Tipo de endpoint | Exemplo | Guard |
| --- | --- | --- |
| Público, só leitura | previsão de chegada, lista de linhas | Limite de requisições por IP (rate limit) e validação da entrada |
| Do operador | ver alertas, aceitar/rejeitar/ajustar | **Autenticação obrigatória** + rate limit + validação |
| Que chama IA | triagem de um alerta | Só operador autenticado. Nunca exposto ao público (custa dinheiro) |
| Administrativo | recarregar dados, gerar CSVs | Só operador autenticado, ou nem exposto (roda como script) |

Regras:

- **Negar por padrão.** Endpoint novo nasce protegido. Se for público, isso é decidido e escrito.
- **Valide toda entrada** (tipo, tamanho, formato). `stop_id` e `servico` são texto curto; recuse o resto.
- **Nunca monte SQL juntando texto.** Use consulta parametrizada ou o ORM.
- **CORS** liberado só para o domínio do nosso frontend.
- Erro devolvido ao cliente não mostra stack trace nem detalhe interno.
- **Na nossa stack:** os guards ficam em `backend/app/guards.py` e entram nas rotas com `Depends(...)` do FastAPI. O operador faz login pelo Supabase Auth, e o backend confere o token (JWT) em toda rota de operador. Chaves (`ANTHROPIC_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) existem só no Railway, nunca na Vercel.
- **Quem é operador:** conta do Supabase Auth com `app_metadata.papel = "operador"`. Só a service role muda `app_metadata`, então quem se cadastrar sozinho recebe 403. Sem token, 401.
- **Banco:** toda tabela nasce com Row Level Security ligado (`backend/migrations/`). Sem política, `anon` e `authenticated` não leem nem gravam nada; só o backend acessa, com a service role. O navegador nunca fala direto com as tabelas.

## LGPD

- **Colete o mínimo.** Do operador, só um identificador (ex.: "Gabriel (time)"). Nada de CPF, e-mail ou telefone.
- **Diga para que serve.** A tela do operador informa que a decisão e o nome ficam registrados para auditoria.
- **Passageiro é anônimo.** A consulta de previsão não pede login nem guarda quem consultou.
- **Não mande dado pessoal para a IA.** O prompt de triagem leva o evento e a evidência, não o nome do operador.
- **Logs** não guardam IP completo nem dado pessoal além do necessário.
- Cite a fonte dos dados: "SMTR, Prefeitura do Rio de Janeiro".
