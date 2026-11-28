# No Ponto

**Saber quando o ônibus chega, saber o que deu errado na linha antes do passageiro, e deixar uma pessoa da operação decidir o que é avisado.**

**Time:** Mente Boa · **Integrantes:** Gabriel Pereira (@gaabrielpereiraa), Júlia Carneiro (@juuj-carneiro), Antonio Lenz Cesar (@antoniolenzcesar)
**Trilha:** Prefeitura do Rio · Desafio "Monitor Inteligente da Mobilidade" (Prefeitura do Rio + 1565, dados da SMTR)

## Links

| O quê | Endereço |
| --- | --- |
| **Aplicação (abra esta)** | **https://builders-day.onrender.com** |
| Passageiro (sem login) | https://builders-day.onrender.com |
| Operadora do CCO (login de **operador**, enviado aos jurados em canal privado) | https://builders-day.onrender.com/operador |
| Área da Prefeitura, com o chat "Pergunte aos dados" (login de **Prefeitura**, outra conta, enviado junto) | https://builders-day.onrender.com/prefeitura |
| API (FastAPI) | https://builders-day-production.up.railway.app |
| Nosso feed GTFS-realtime Trip Updates (bônus), versão legível | https://builders-day-production.up.railway.app/previsao/gtfs-rt/trip-updates?formato=json |
| O mesmo feed em protobuf (para Moovit, Google Maps etc.) | https://builders-day-production.up.railway.app/previsao/gtfs-rt/trip-updates |

> O backend reinicia o replay a cada deploy e leva cerca de 3 minutos para ficar pronto. Se a primeira tela demorar, espere um pouco e recarregue.

---

## O problema

Duas pessoas sofrem com o ônibus do Rio todos os dias, e nenhuma tem a informação na hora:

- **A operadora do Centro de Controle Operacional (CCO) da SMTR.** A Prefeitura tem o planejado (GTFS) e o realizado (GPS de cerca de 4 mil ônibus a cada ~10 s), mas não cruza os dois em tempo real. Atraso, ônibus que some e desvio só são apurados no dia seguinte (D+1) ou horas depois. A falha vira informação quando o passageiro já esperou.
- **O passageiro, cerca de 3 milhões por dia.** Em 485 das 494 linhas o GTFS só diz "passa a cada X minutos". Ele espera sem saber, e ninguém avisa quando a linha está com problema. Para quem é cego ou tem baixa visão, não há nem o letreiro.

**Custo:** minutos de espera sem informação para quem está no ponto, e uma operação que reage depois do fato. (Não temos dado de demanda, então não multiplicamos por passageiros.)

## A solução, em uma frase

O No Ponto prevê quando cada ônibus chega, detecta o que saiu do planejado, usa agentes de IA para investigar cada alerta e propor o aviso, e **uma pessoa da operação decide** o que chega ao passageiro. O passageiro também pode perguntar ao **Bora**, um agente que acha a linha (direta ou com troca) e responde em voz alta.

## O que entregamos, nível por nível

| Nível do desafio | O que fizemos | Onde ver |
| --- | --- | --- |
| **1 · Previsão de chegada** | Modelo próprio (posição no traçado + tempo típico por trecho + trânsito de agora), treinado com sábados históricos e alimentado pelo GPS por `shape_id`. **80,3% das previsões com erro de até 2 min** no dia de validação, contra 40,9% da linha de base oficial. A meta é 90%: ainda não chegamos. | Tela do passageiro, `GET /previsao/ponto`, `entregas/` |
| **2 · Detector de eventos** | **Regras em Python**, sem IA: comboio, buraco de intervalo, desvio de itinerário, atraso e viagem que não saiu, cada um com evidência e confiança. "Viagem que não saiu" compara o GTFS programado com o GPS (15 min de folga, no máximo 1 alerta por linha por hora; [docs/viagem-nao-saiu.md](docs/viagem-nao-saiu.md)). Roda a cada 30 s de replay, em menos de 1 s para a rede inteira. | Fila do `/operador`, `GET /eventos` |
| **3 · Triagem + humano** | Agente de triagem com ferramentas, autoconferência e um **revisor de outro modelo** que tenta derrubar a recomendação. A operadora aceita, ajusta ou rejeita; a decisão fica registrada com nome e horário, e só aviso aprovado chega ao passageiro. | `/operador`, `GET /avisos`, auditoria em `/prefeitura` |
| **Bônus · GTFS-realtime** | Publicamos o **nosso** feed Trip Updates com as nossas previsões (a SMTR não tem `trip-updates`). No ao vivo, lemos o `vehicle-positions` oficial. | Links acima |

**Extras:** Bora (rota por conversa e voz), botão "Ouvir" e uso com leitor de tela, planejador de rotas com uma troca (trechos a pé desenhados pelas ruas, espera do ônibus corrigida), modo caos para a demonstração, e a área da Prefeitura com oito telas (visão geral, ocorrências, incidentes, recomendações, auditoria, saúde dos dados, boletim e o chat "Pergunte aos dados").

## Como testar (para o jurado)

> **Roteiro da apresentação de 3 minutos** (fala, cliques, plano B e perguntas prováveis): [`docs/demo.md`](docs/demo.md).

> **Use o modo Replay** (botão no topo da tela). Ele roda sobre os dados oficiais do desafio com **horário simulado visível**. O modo Ao vivo usa o GTFS-Realtime da SMTR (posições dos ônibus, atualizadas a cada 30 s); se o feed cair, a tela abre no Replay com aviso.

**1. Passageiro (sem login), cerca de 1 minuto**
1. Abra https://builders-day.onrender.com e toque em **Replay**.
2. Toque em **"Já sei a minha linha"**, digite **483**, escolha o sentido e um ponto (ex.: Estação Penha) e toque em **Buscar ônibus**. Ou diga onde você está e para onde vai (por endereço ou "Usar minha localização").
3. Veja os próximos ônibus com o tempo de chegada e aperte **Ouvir**: a previsão é lida em voz alta.

**2. Operadora do CCO (login de demonstração), cerca de 7 minutos**
1. Entre em **Operador**. A fila mostra os alertas que o detector encontrou e que os agentes já investigaram.
2. **Modo caos:** peça "remover ônibus" na linha **483**. A resposta diz em quantos minutos o buraco deve aparecer (cerca de 5 min de horário simulado).
3. Quando o alerta "provocado pelo modo caos" chegar, abra-o e veja:
   - a evidência do detector;
   - **"O que o agente investigou"**: as ferramentas que a IA escolheu chamar e o que cada uma devolveu;
   - a recomendação (avisar ou não, texto sugerido, confiança) e o parecer do **revisor**, outro modelo que tenta derrubá-la.
4. **Aceite, ajuste ou rejeite.** A decisão fica registrada com o seu nome e o horário.
5. Se aceitou, o aviso aparece para o passageiro daquela linha (tela do passageiro e `GET /avisos?servico=483`).

**3. Bora (sem login):** "quero ir da Praça Seca para a Saens Peña". O agente procura os pontos, pergunta quando o lugar é ambíguo, acha a linha direta ou com uma troca, e responde com o tempo do ônibus de agora.

**4. Prefeitura (conta de Prefeitura, diferente da do operador):** abra `/prefeitura`, aba **Pergunte aos dados**, e toque em uma das 6 perguntas prontas ou em **Ver demo guiada**. Cada resposta mostra os números com o selo de verificado e, em "Como cheguei nisso", as consultas que de fato rodaram.

## Ao vivo e replay, com honestidade

- **Replay:** reproduz o GPS oficial do caso do desafio como se fosse agora. A tela **sempre mostra o horário simulado** e o selo "Replay". É nele que rodam o detector, a triagem e o modo caos.
- **Ao vivo:** lê o GTFS-Realtime `vehicle-positions` da SMTR a cada 30 s (nunca mais rápido, por causa do limite compartilhado) e serve a previsão e o nosso feed. Se o feed oficial não responder, a tela abre no replay e diz por quê.
- **Nenhum resultado é fixo no código.** Toda previsão, evento e triagem é calculada na hora sobre os dados do instante. Um registro de GPS só vale em T se `datetime < T` e `minuto_utc < T` (nada do futuro), e um teste garante que nenhuma evidência de evento é posterior ao horário em que ele foi detectado.

## Arquitetura

```mermaid
flowchart LR
  subgraph Fontes
    SMTR["SMTR GTFS-Realtime<br/>vehicle-positions (a cada 30 s)"]
    REP["GPS oficial do desafio<br/>(replay, horário simulado)"]
    GTFS["GTFS estático"]
  end
  subgraph Backend["Backend FastAPI (Railway)"]
    N1["Nível 1 · Previsão<br/>código, sem IA"]
    N2["Nível 2 · Detector<br/>regras, sem IA"]
    N3["Nível 3 · Agente de triagem<br/>+ autoconferência"]
    REV["Revisor<br/>(outro modelo)"]
    BORA["Bora<br/>agente do cidadão"]
    PREF["Pergunte aos dados<br/>agente só leitura"]
    FEED["Feed GTFS-rt<br/>Trip Updates"]
  end
  LLM["IA: Gemini (Vertex AI)<br/>ou Claude, por LLM_PROVIDER"]
  SB[("Supabase<br/>login + registro, RLS")]
  WEB["Frontend Next.js estático (Render)<br/>passageiro · /operador · /prefeitura"]
  OP(["Operadora humana"])

  SMTR --> N1
  REP --> N1
  GTFS --> N1
  N1 --> N2 --> N3 --> REV
  N3 -. ferramentas .-> N1
  N3 --- LLM
  REV --- LLM
  BORA --- LLM
  PREF --- LLM
  N1 --> FEED
  REV --> WEB --> OP
  OP -- "aceita / ajusta / rejeita" --> SB
  N3 --> SB
  PREF --> SB
  WEB <--> Backend
```

Em texto, o caminho de um alerta:

```
GPS (replay ou ao vivo)
  → Nível 1 · Previsão (código): posição no traçado + tempo típico por trecho + trânsito de agora
  → Nível 2 · Detector (regras): comboio, buraco, desvio, atraso → evento com evidência e confiança
        só eventos com confiança ≥ 0,6 seguem (custo)
  → Nível 3 · Agente de triagem: escolhe entre 6 ferramentas sobre os dados do instante,
        recomenda avisar ou não, com texto falável e confiança
     ├ Autoconferência (código): todo número do texto precisa vir de uma ferramenta; senão volta ao agente
     └ Revisor (OUTRO modelo): tenta derrubar a recomendação com as mesmas ferramentas
  → Operadora (humana): aceita, ajusta ou rejeita; decisão registrada (nome + horário)
        confiança baixa, texto reprovado ou revisor contra → "precisa de olho humano", no topo da fila
  → Passageiro: só vê aviso que uma pessoa aprovou (tela, voz, GET /avisos)
```

### Quem detecta e quem tria ("modelo diferente", exigência do desafio)

| Papel | Quem faz |
| --- | --- |
| Detector (Nível 2) | **Regras**, sem IA: `regra-buraco-v1`, `regra-comboio-v1`, `regra-desvio-v1`, `regra-atraso-v1`, `regra-nao-saiu-v1` |
| Triagem (Nível 3) | **Gemini 3.6 Flash** no Vertex AI (no deploy); com `LLM_PROVIDER=claude`, Claude Sonnet 5.5 |
| Revisor da triagem | **Gemini 3.5 Flash-Lite**, um modelo diferente do da triagem; com Claude, Claude Haiku 5.5 |
| Bora e Pergunte aos dados | Gemini 3.5 Flash-Lite (ou Claude Haiku 5.5) |

O modelo que respondeu fica gravado em cada triagem e em cada linha de `decisoes.csv`. O provedor é trocável por uma variável (`backend/app/llm.py`, [D-014](docs/decisoes.md)): trocamos para o Gemini no meio do evento, quando o crédito da Anthropic acabou, sem mudar o fluxo. `GET /` da API mostra qual provedor está ativo.

### Por que é agêntico e não "IA que escreve texto"

- **Os agentes decidem os passos.** A triagem escolhe quais ferramentas chamar em cada alerta (até 6), e o caminho muda de um caso para outro. Os passos ficam gravados e aparecem na tela.
- **Usam ferramentas de verdade** sobre os dados do instante: passagens no ponto, previsão do Nível 1, vizinhos da linha, qualidade do GPS e decisões anteriores da operadora. O agente nunca lê o GPS bruto (1,8 milhão de registros): o código calcula, e o agente investiga o JSON de um alerta.
- **Conferem o próprio resultado:** a autoconferência em código e um revisor com outro modelo.
- **Sabem quando chamar o humano:** confiança baixa, revisor contra ou texto reprovado põem o alerta no topo da fila.
- **Aprendem com a operadora:** as decisões humanas parecidas (sem o nome do operador) voltam como exemplo para o agente.
- **"Pergunte aos dados"** ([docs/prefeitura.md](docs/prefeitura.md)) é um agente com 6 ferramentas só de leitura, sem SQL livre. Ele responde em blocos com esquema fechado (texto, número, gráfico, tabela, mapa, fontes, ação), nunca em HTML do modelo; entende "incidentes", "problemas", "alertas", "mapa" e "zona", pergunta de volta com opções clicáveis quando a pergunta é ambígua, os números são recontados no registro antes do selo "verificado", e as consultas que rodaram aparecem na resposta e na auditoria.

### Stack

Next.js + TypeScript + Tailwind (site estático no Render) · Python 3.12 + FastAPI (Railway) · Supabase (Auth e Postgres com RLS) · Gemini no Vertex AI ou Claude (Anthropic), trocáveis · Leaflet com fundo CARTO. Decisões e motivos em [`docs/decisoes.md`](docs/decisoes.md).

## Resultados

**Previsão (Nível 1)**, treinada só com 07 e 14/11 e medida em 21/11 (dia fora do treino). Detalhes em [D-003](docs/decisoes.md).

| Conjunto | Erro ≤ 2 min | Linha de base oficial |
| --- | --- | --- |
| Rede inteira, 21/11 (21.376 pedidos com resposta) | **80,3%** | 40,9% |
| Exemplo 629 / 557 / 483 / 867 / 863 | 83,3% / 80,4% / 66,9% / 91,7% / 74,6% | 45,2% / 38,3% / 26,1% / 46,9% / 42,6% |

Por horizonte: até 5 min, 97,2%; de 5 a 10 min, 81,1%; de 10 a 20 min, 63,0%. A meta da Prefeitura é 90%.

**Detector (Nível 2)**
- As passagens que ele calcula batem **100%** (a menos de 5 s) com as chegadas observadas oficiais nos exemplos 483, 629 e 867.
- A tabela "Intervalos observados" dos 5 `guia.md` oficiais se repete: passagens, mediana, comboios, buracos, maior intervalo e horário. A única diferença é a mediana de um sentido da 483 (3,5 contra 3,7 min).
- Rede inteira (caso principal, 80 min): 198 comboios, 54 buracos, 89 desvios e 141 atrasos candidatos. Cada tick de 30 s leva menos de 1 s.

**Triagem (Nível 3)**

> **A PREENCHER (Gabriel), depois da sessão de decisões no `/operador`:**
> Concordância entre IA e operadora em `<N>` decisões: `<X>%` (meta da Prefeitura: 85%). Fonte: `GET /operador/concordancia`.

## Entregas

| Arquivo | Conteúdo | Situação |
| --- | --- | --- |
| [`entregas/previsoes-caso-principal.csv`](entregas/previsoes-caso-principal.csv) | 42.480 pedidos, todos respondidos | pronto |
| [`entregas/previsoes-caso-adicional.csv`](entregas/previsoes-caso-adicional.csv) | 226 pedidos, todos respondidos | pronto |
| `entregas/eventos.csv` | Eventos do detector no replay, colunas oficiais (`GET /operador/exportar/eventos.csv`) | **a preencher** |
| `entregas/decisoes.csv` | Decisões humanas sobre os alertas triados, colunas oficiais (`GET /operador/exportar/decisoes.csv`) | **a preencher** |

Os eventos provocados pelo modo caos são demonstração e ficam fora dos CSVs.

## Rodar localmente

Pré-requisitos: Python 3.12, Node 20 ou mais novo.

**Backend** (detalhes e todos os endpoints em [`backend/README.md`](backend/README.md)):

```bash
cd backend
# dados oficiais do desafio, fora do Git, em ../data/oficial/
git clone --depth 1 --filter=blob:none --sparse https://github.com/jucmaluco/builders-day-rio.git ../data/oficial
git -C ../data/oficial sparse-checkout set mobilidade
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp ../.env.example ../.env    # preencha só o que for usar
.venv/bin/uvicorn app.main:app --reload    # http://localhost:8000, usa o modelo pronto em modelo/
```

Sem chave de IA o backend sobe igual: os alertas chegam como "triagem indisponível" com o motivo, e a operadora decide sozinha.

**Frontend** (guia em [`docs/frontend/`](docs/frontend/README.md)):

```bash
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev    # http://localhost:3000
```

### Variáveis de ambiente

Só os nomes. Os valores ficam no painel do Railway, do Render e no `.env` local, nunca no Git. Lista comentada em [`.env.example`](.env.example).

| Onde | Variáveis |
| --- | --- |
| Backend, básico | `FRONTEND_URL` (CORS), `DATA_DIR`, `MODO` (`aovivo` ou `replay`), `MODELO_PREVISAO`, `GPS_REPLAY`, `REPLAY_INICIO`, `FONTE_AOVIVO`, `GTFS_RT_URL`, `GTFS_ESTATICO_URL` |
| Backend, IA | `LLM_PROVIDER` (`claude` ou `gemini`), `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_CLOUD_PROJECT` (liga o Vertex AI), `GEMINI_MODELO_TRIAGEM`, `GEMINI_MODELO_REVISOR`, `GEMINI_MODELO_BORA`, `GEMINI_MODELO_PREFEITURA`, `MODELO_TRIAGEM`, `MODELO_REVISOR`, `MODELO_BORA`, `MODELO_PREFEITURA`, `MODELO_PREFEITURA_AGENTE` |
| Backend, tetos de custo | `LLM_MAX_CHAMADAS_HORA`, `MAX_TRIAGENS_POR_HORA`, `BORA_MAX_POR_HORA` |
| Backend, Supabase | `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (segredo, só no backend), `SUPABASE_DB_URL` (só para aplicar `migrations/`) |
| Backend, e-mail (opcional) | `EMAIL_PROVEDOR` (`resend` ou `brevo`), `RESEND_API_KEY` ou `BREVO_API_KEY`, `EMAIL_REMETENTE` |
| Backend, trechos a pé | `WALK_ROUTER` (`osrm` padrão, sem chave; `google`; ou `reta`, que volta ao desenho em linha reta), `GOOGLE_MAPS_API_KEY` (só para `google`; sem ela cai no OSRM), `OSRM_FOOT_URL`, `WALK_ROUTER_MAX_POR_MIN` |
| Frontend | `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_CARTO_KEY` (sem ela, o mapa usa o OpenStreetMap) |

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

**180 testes em cerca de 6 s, 85% de cobertura.** Todos rodam offline e sem chaves: Supabase, SMTR e IA são trocados por versões falsas nos testes. Cobrem previsão, detector, triagem e revisor, guards e LGPD, provedor de IA, chat da Prefeitura, GTFS-realtime e rotas, e rodam no GitHub Actions em todo PR do backend. O mapa de cada parte para o seu arquivo de teste está em [`docs/testes.md`](docs/testes.md). O frontend não tem testes automatizados.

Além dos testes, há a validação contra os dados oficiais: `python -m scripts.validar_detector` (detector) e o `avaliar_previsao.py` oficial do desafio (previsão), como em [D-003](docs/decisoes.md).

## Segurança e LGPD

Regras completas em [`docs/seguranca-lgpd.md`](docs/seguranca-lgpd.md).

- **Sem dado pessoal na operação.** Os dados são de veículos, linhas e pontos. O passageiro usa o app sem login. A posição de quem usa o Bora nunca vai para o modelo de IA.
- **Guards em todo endpoint sensível.** Operador e Prefeitura são **papéis separados**: `/operador` exige `app_metadata.papel = "operador"` e `/prefeitura` exige `app_metadata.papel = "prefeitura"` (sem token: 401; papel errado: 403; veja `backend/app/guards.py`). Para a demonstração aos jurados é preciso uma conta de cada papel. Sessão expirada leva de volta ao login da área. Endpoints públicos (`/avisos`, `/bora`, previsão) têm rate limit.
- **RLS no Supabase.** As tabelas `eventos`, `triagens` e `decisoes` só são acessadas pela service role do backend.
- **Chaves só no backend.** O frontend é estático e só fala com a API; nenhuma chave de IA chega ao navegador.
- **IA com limites:** ferramentas só de leitura, teto de chamadas por hora, e o nome do operador nunca é mandado ao modelo.
- **Conta do passageiro (opcional, para a rotina):** nada é guardado antes do consentimento explícito, e `DELETE /conta` apaga os dados e o login.

## Estrutura de pastas

```
frontend/            Next.js: passageiro (app/), /operador, /prefeitura, /conta; lib/api.ts é o único lugar que chama a API
backend/app/         FastAPI
  previsao/          Nível 1, planejador de rotas, leitor GTFS-rt e o nosso feed Trip Updates
  eventos/           Nível 2, detector por regras
  triagem/           Nível 3, agente de triagem, autoconferência e revisor
  prefeitura/        painel e agente "Pergunte aos dados"
  routes/            um arquivo de rotas por assunto
  llm.py             provedor de IA trocável (Claude ou Gemini)
backend/tests/       testes
backend/scripts/     treino, CSVs de entrega, validação
backend/migrations/  tabelas do Supabase
backend/modelo/      modelo de previsão pronto, versionado (D-004)
entregas/            CSVs pedidos pelo desafio
docs/                regras, decisões e contexto do desafio
```

Detalhes em [`docs/estrutura-de-pastas.md`](docs/estrutura-de-pastas.md).

## O que veio pronto

- **Dados:** GPS, GTFS, exemplos, casos e scripts oficiais do desafio (SMTR, Prefeitura do Rio de Janeiro). A geometria de `scripts/chegadas_observadas.py` foi copiada para `backend/app/previsao/modelo.py`, para usar a mesma régua do gabarito.
- **Ao vivo:** GTFS-Realtime `vehicle-positions` da SMTR (`dados.mobilidade.rio`), consultado a cada 30 s ([D-010](docs/decisoes.md)).
- **Bibliotecas:** FastAPI, Uvicorn, NumPy, Pydantic, SDK `anthropic` · Next.js, React, Tailwind, axios, lucide-react, Leaflet e react-leaflet, `@supabase/supabase-js`. O protobuf do GTFS-rt é lido e escrito por um código pequeno nosso, sem dependência nova.
- **Serviços:** Supabase (Auth e Postgres), Vertex AI (Gemini) e API da Anthropic (Claude), mapa base da CARTO, busca de endereço e caminhos a pé no OpenStreetMap (Nominatim e OSRM; opcionalmente Google Routes) e Brevo ou Resend (e-mail da rotina, em HTML com alternativa em texto).

## Como a IA foi usada para construir

Cada integrante trabalhou com o seu Claude Code. As regras do projeto ([`CLAUDE.md`](CLAUDE.md) e [`docs/`](docs/)) funcionam como memória compartilhada: gitflow com um PR curto por tarefa e merge por squash ([`docs/gitflow.md`](docs/gitflow.md)), quadro de quem faz o quê ([`docs/quadro.md`](docs/quadro.md)), decisões registradas com motivo e aprovação ([`docs/decisoes.md`](docs/decisoes.md)) e um hook que, a cada `git pull`, mostra ao Claude de cada pessoa as regras que mudaram. Os PRs do backend trazem testes e a validação contra os dados oficiais.

## Limitações (honestas) e próximos passos

- A previsão está em 80% com erro de até 2 min (meta: 90%). Ela erra mais nos horizontes de 10 a 20 min e com o ônibus parado no terminal.
- O detector e os agentes rodam sobre o **replay**. O modo ao vivo serve à previsão e ao feed, e depende do GTFS-Realtime da SMTR estar no ar.
- Eventos são **candidatos**: não há confirmação oficial da SMTR. "Viagem que não saiu" usa o GTFS por frequência (sem horário exato por viagem) e não trata feriado.
- O feed Trip Updates não traz `trip_id`, porque o GPS quase nunca traz um que bata com o GTFS; a viagem é identificada por linha e veículo.
- Rotas com no máximo uma troca, só ônibus municipal. O Bora só responde sobre o "agora".
- **Próximos passos:** detector e agentes no ao vivo, Service Alerts no nosso feed para Moovit e Google Maps, aviso ativo por WhatsApp a quem usa a linha, e o mesmo motor para BRT, VLT e vans.
