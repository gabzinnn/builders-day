# Quadro: quem está fazendo o quê

Uma pessoa por área. Antes de criar uma branch, olhe aqui e no GitHub (ver "Antes de criar a branch" em [gitflow.md](gitflow.md)). Ao criar a branch, atualize a sua linha no mesmo PR. Ao terminar a área, marque como feita.

| Área | Pessoa | Branch | PR | Situação |
| --- | --- | --- | --- | --- |
| Backend previsão + tela do passageiro (Nível 1) | gaabrielpereiraa | `feat/previsao-nivel1` | #11 | feita; coordenadas para o mapa em `feat/previsao-coordenadas` (juuj-carneiro, campos novos opcionais) |
| Frontend: componentes, passageiro, operador (telas de todo o back existente) | juuj-carneiro | `feat/frontend-rodape` | | #13 a #49 feitos (modo caos, Bora, entregas e botão de acessibilidade incluídos); rodapé com a identidade em andamento |
| Visual unificado: componentes de base (botão, recado, selo da linha, seletor, topo das telas, login) usados no passageiro e no operador | antoniolenzcesar | `claude/fervent-maxwell-9usvfm` | | feita no PR; não mexe no rodapé (fica com o #51 da Júlia) |
| Minha rotina (extra 2.2): cadastro com nome e CPF validados, editor de trajetos e aviso por e-mail (Resend) na hora de sair | antoniolenzcesar | `claude/fervent-maxwell-9usvfm` | | em PR; aguarda o ok do Gabriel (serviço de e-mail) e as migrações 002 e 003 no Supabase |
| Área da Prefeitura (/prefeitura): `/admin/*` e chat "Pergunte aos dados" | antoniolenzcesar | `claude/fervent-maxwell-9usvfm` | | backend no ar (#64); tela `/prefeitura` com as 8 abas e o chat em PR; chat como agente com ferramentas de leitura em `feat/prefeitura-agente` (gabzinnn, D-013) |
| Detector de eventos (Nível 2) | antoniolenzcesar | `feat/detector-eventos` | | buraco, comboio, desvio e atraso por regras, no replay (#18, #20, #29); viagem que não saiu pela frequência do GTFS (`docs/viagem-nao-saiu.md`) |
| Triagem (Nível 3) | antoniolenzcesar | `feat/triagem-agente` | | triagem + revisor (outro modelo) no replay (#20, #22); aviso aprovado ao passageiro (#25); registro no Supabase (#26, Gabriel) |
| Modo ao vivo (GPS da SMTR) na previsão e na tela | gaabrielpereiraa | `feat/previsao-ao-vivo` | #23 | feita (D-005); detector e triagem seguem no replay. Fonte trocada para o GTFS-Realtime em `feat/aovivo-gtfs-rt` (gabzinnn, D-010); nosso feed Trip Updates em `feat/gtfs-rt-trip-updates` (D-012) |
| Mapa com fundo CARTO (chave na Vercel) | gaabrielpereiraa | `fix/mapa-carto` | #30 | feita |
| Supabase: banco, login do operador, papel no guard | gaabrielpereiraa | `feat/supabase-operador` | | tabelas `eventos`, `triagens` e `decisoes` com RLS; `Registro` grava no Supabase; guard exige papel de operador; operador de teste criado |
| Rotas origem → destino (extra 2.3): planejador no backend e a tela "onde você está / para onde vai" | juuj-carneiro | `feat/previsao-rotas` (#31, feita), `feat/frontend-rotas` | | rotas diretas e a tela feitas (#31, #33); baldeação de uma troca feita; planejador por rodadas com espera pela frequência em `feat/rotas-planejador` (gaabrielpereiraa, D-007); pedido do juuj-carneiro |
| Bora (agente do cidadão, chat e voz) | antoniolenzcesar | `feat/bora` | | backend; tela do chat com o juuj |
| Conta do passageiro (rotina e "quando sair") | antoniolenzcesar | `feat/conta-passageiro` | | backend e tela de criar conta/entrar |
| Deploy | gaabrielpereiraa | `chore/modelo-versionado` | | Railway e Vercel publicam sozinhos da `main`; modelo versionado (D-004) |
| Debug geral do produto no ar (passageiro e operador) | gaabrielpereiraa | `fix/abre-no-replay-sem-gps` | #38 | tela abre no replay quando a API da SMTR não manda GPS; falta a ANTHROPIC_API_KEY no Railway (triagem indisponível no ar) |
| Provedor de IA trocável (Claude ou Gemini) para triagem, revisor, Bora e Prefeitura | gabzinnn | `feat/llm-gemini` | | `backend/app/llm.py` (D-014); Gabriel põe `GEMINI_API_KEY` e `LLM_PROVIDER=gemini` no Railway |
| Testes do backend: dependências de dev, pytest com cobertura, testes de GTFS-rt, guards e rotas, CI no GitHub Actions | gabzinnn | `chore/testes-backend` | | em PR (docs/testes.md) |
