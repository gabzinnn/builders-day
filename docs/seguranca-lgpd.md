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
| **Exceção: o Bora** (`POST /bora`, agente do cidadão) | "quero ir da Praça Seca à Tiradentes" | Público, liberado pelo Gabriel em 28/11 (pedido repassado por Antonio). Limite de 6 perguntas por minuto por IP, teto global por hora (`BORA_MAX_POR_HORA`, padrão 300), entrada validada (texto até 300 caracteres, histórico até 8 turnos), modelo barato (Claude Haiku 5.5) e só ferramentas de leitura de dado público. Sem chave ou no teto, responde que está fora do ar |
| Administrativo | recarregar dados, gerar CSVs | Só operador autenticado, ou nem exposto (roda como script) |

Regras:

- **Negar por padrão.** Endpoint novo nasce protegido. Se for público, isso é decidido e escrito.
- **Valide toda entrada** (tipo, tamanho, formato). `stop_id` e `servico` são texto curto; recuse o resto.
- **Nunca monte SQL juntando texto.** Use consulta parametrizada ou o ORM.
- **CORS** liberado só para o domínio do nosso frontend.
- Erro devolvido ao cliente não mostra stack trace nem detalhe interno.
- **Na nossa stack:** os guards ficam em `backend/app/guards.py` e entram nas rotas com `Depends(...)` do FastAPI. O operador faz login pelo Supabase Auth, e o backend confere o token (JWT) em toda rota de operador. Chaves (`ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) existem só no Railway, nunca no frontend (Render ou Vercel), no Git, em log ou no chat.
- **Provedor de IA (D-014):** `LLM_PROVIDER` (`claude` ou `gemini`), `GEMINI_API_KEY`, `GOOGLE_CLOUD_PROJECT` (opcional, Vertex), `GEMINI_MODELO_TRIAGEM`, `GEMINI_MODELO_REVISOR`, `GEMINI_MODELO_BORA`, `GEMINI_MODELO_PREFEITURA`, `LLM_MAX_CHAMADAS_HORA`. No AI Studio a chave vai só no cabeçalho `x-goog-api-key`; no Vertex vai na query, e a URL nunca é registrada. Mensagem de erro do Gemini passa por filtro que troca a chave por `***`. Para a IA só vão dados do evento e das ferramentas, nunca dado pessoal do passageiro.
- **Quem é operador:** conta do Supabase Auth com `app_metadata.papel = "operador"`. Só a service role muda `app_metadata`, então quem se cadastrar sozinho recebe 403. Sem token, 401.
- **Quem é da Prefeitura:** conta com `app_metadata.papel = "prefeitura"` (guard `prefeitura`, rotas `/admin/*`). Não é operador e o operador não entra na área dela. Só a Prefeitura cria contas de operador (`POST /admin/operadores`, que usa a service role no backend); a resposta nunca devolve a senha. Ver D-015.
- **Banco:** toda tabela nasce com Row Level Security ligado (`backend/migrations/`). Sem política, `anon` e `authenticated` não leem nem gravam nada; só o backend acessa, com a service role. O navegador nunca fala direto com as tabelas.

## LGPD

- **Colete o mínimo.** Do operador, só um identificador (ex.: "Gabriel (time)"). Nada de CPF, e-mail ou telefone.
- **Diga para que serve.** A tela do operador informa que a decisão e o nome ficam registrados para auditoria.
- **Passageiro é anônimo por padrão.** A consulta de previsão, as rotas e o Bora não pedem login nem guardam quem consultou.
- **Conta do passageiro é opcional** (liberada pelo Gabriel em 28/11, pedido repassado por Antonio), só para salvar rotina e preferências:
  - e-mail e senha ficam **só no Supabase Auth**; a nossa tabela (`contas_passageiro`, `backend/migrations/002`) guarda só o id da conta, a data do consentimento, as preferências e a rotina (pontos, dias e horário; nunca a coordenada do aparelho);
  - **consentimento explícito antes de guardar qualquer dado** (`POST /conta/consentimento`), com o texto do que é guardado e para quê;
  - a pessoa **vê e apaga** os próprios dados quando quiser: "Apagar minha conta" (`DELETE /conta`) apaga a linha e o login do Auth, sem volta;
  - conta de passageiro **não** é conta de operador: as rotas do operador continuam exigindo `app_metadata.papel = "operador"`;
  - **nome e CPF no cadastro** (aprovado pelo Gabriel em 28/11, pedido do Antonio): ficam **só no Supabase Auth** (`user_metadata`), nunca na nossa tabela nem em log, e o CPF aparece mascarado na tela (`***.982.247-**`). A tela confere o nome (nome e sobrenome, só letras) e os dígitos verificadores do CPF, e o banco confere de novo e recusa CPF repetido (`backend/migrations/003_cadastro_passageiro.sql`). Atenção: o `user_metadata` viaja dentro do token de login; o backend nunca registra o token. Operador continua sem CPF;
  - **Minha conta** (`/conta/dados`, pedido do Antonio em 28/11): a pessoa vê os próprios dados e edita o **nome** e o **e-mail** direto no Supabase Auth (o gatilho da migração 003 confere o nome de novo; e-mail novo só vale depois do link de confirmação). O **CPF não muda** e aparece mascarado. Para **trocar a senha**, a tela confere a senha atual antes (`signInWithPassword`). O histórico mostra só o que já existe (conta criada, último acesso, consentimento, trajetos): não guardamos viagens, buscas, localização nem os e-mails de aviso enviados.
  - **aviso por e-mail da agenda** (pedido do Antonio em 28/11, aguarda o ok do Gabriel): só para a rotina em que a pessoa ligou "avisar por e-mail", só no e-mail do próprio login. O e-mail é lido do Supabase Auth na hora de enviar e **não** é copiado para a nossa tabela nem para log. O texto leva só a linha, o ponto e os horários. O envio passa pelo Resend ou pelo Brevo (`EMAIL_PROVEDOR`, D-015), serviços externos de e-mail: o escolhido recebe o endereço e o texto do aviso. A chave (`RESEND_API_KEY` ou `BREVO_API_KEY`) fica só no Railway. Quando o envio falha, o log mostra o e-mail **mascarado** (`m***@gmail.com`), nunca inteiro, e nunca a chave. Desligar o aviso ou apagar a conta para os e-mails na hora.
- **Bora:** a conversa não é guardada no servidor (o histórico vem do navegador a cada pergunta). A posição do aparelho é opcional, pedida só quando a pessoa toca no botão, usada só naquela resposta e nunca enviada ao modelo. Preferências (linhas a evitar, caminhada) ficam no navegador. Áudio é transcrito no próprio navegador: nenhum áudio chega ao servidor.
- **Não mande dado pessoal para a IA.** O prompt de triagem leva o evento e a evidência, não o nome do operador.
- **Logs** não guardam IP completo nem dado pessoal além do necessário.
- Cite a fonte dos dados: "SMTR, Prefeitura do Rio de Janeiro".
