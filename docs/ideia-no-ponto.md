# No Ponto: proposta de produto e plano de construção

> Builders Day Rio · 28/11/2026 · Trilha Prefeitura do Rio (Desafio 10) · Time de 3 pessoas · Prazo **17h30**
> **Status: PROPOSTA, aguardando aprovação do Gabriel.**

---

## 0. Leia primeiro (para o Claude de cada pessoa)

1. **Este documento é uma proposta.** Até o Gabriel aprovar as decisões da seção 1, valem as regras do `CLAUDE.md` e dos `.md` em `docs/`. Onde este documento conflitar com uma regra existente, **a regra existente vence** até a decisão ser aprovada e registrada em `docs/decisoes.md`.
2. Tudo aqui já foi escrito para caber na stack aprovada (D-001: Next.js na Vercel, FastAPI no Railway, Supabase, detector por regras e triagem com Claude), na estrutura de `docs/estrutura-de-pastas.md`, no `docs/gitflow.md`, no `docs/seguranca-lgpd.md` e no `docs/acessibilidade.md`.
3. O contexto oficial do desafio está em `docs/desafio/`. Os arquivos oficiais valem mais que este documento.
4. **Nunca use informação do futuro** (regra do instante, seção 5.3). **Nunca invente números.** Evento é candidato, não fato.
5. Ao implementar, siga a prioridade P0 → P1 → P2 (seção 17). P0 desclassifica se faltar.

---

## 1. Decisões para o Gabriel aprovar

Cada item segue o formato de `docs/processo.md`: problema, opções e recomendação. Os itens são **propostas (P-1 a P-9)**, não decisões. Quando o Gabriel aprovar um item, ele vai para `docs/decisoes.md` com o **próximo número D livre** naquele momento, porque outras decisões podem entrar antes.

### P-1 · Nome e posicionamento do produto
- **Problema:** o projeto se chama "Monitor Inteligente da Mobilidade", que é o nome do desafio e o mesmo de todos os outros times.
- **Proposta:** chamar o produto de **No Ponto**. Posicionamento: *"O Moovit mostra o ônibus. O No Ponto diz à cidade o que está dando errado, quanto isso custa ao passageiro e o que fazer, e um humano assina cada aviso."*
- **Recomendação:** aprovar.

### P-2 · Escopo ampliado (os diferenciais da seção 3)
- **Problema:** fazer só os 3 níveis nos deixa iguais aos outros times.
- **Opções:** (a) só os 3 níveis; (b) os 3 níveis + diferenciais marcados P1/P2, que só entram depois do P0 estar no ar.
- **Recomendação:** (b). Nenhum diferencial cria serviço novo: cada um é uma função do backend, uma ferramenta do agente ou uma tela.

### P-3 · Trabalho em paralelo × "um nível por vez"
- **Problema:** `docs/processo.md` diz "não comece o próximo nível sem o anterior funcionando no deploy". Com 3 pessoas, isso deixa 2 paradas.
- **Proposta:** cada pessoa desenvolve o seu nível em paralelo, numa branch própria, mas **a ordem de merge na `main` respeita a regra**:
  1. deploy;
  2. N1 + CSVs;
  3. N2;
  4. N3;
  5. diferenciais.
- **Recomendação:** aprovar e ajustar a frase em `processo.md`.

### P-4 · Modelos de IA
- **Problema:** o desafio exige que a triagem seja um modelo diferente do que gerou o evento. O "advogado do diabo" (seção 10.4) também deveria ser outro modelo.
- **Opções:**
  - (a) Detector por regras + triagem com **Claude Sonnet** + advogado com **Claude Haiku**: mesmo fornecedor, mesma chave, zero dependência nova.
  - (b) Advogado com outro fornecedor: exige mais uma chave e um SDK.
- **Recomendação:** (a), com o nome do modelo gravado em cada decisão.

### P-5 · Dependências novas
| Onde | Dependência | Para quê | Alternativa |
|---|---|---|---|
| backend | `numpy` | Projeção no traçado, reaproveitando o script oficial `chegadas_observadas.py`, que já usa numpy | Nenhuma razoável |
| backend | `anthropic` | Triagem e advogado (já implícito na D-001) | — |
| backend | `psycopg[binary]` | Postgres do Supabase com consulta parametrizada | `supabase-py` |
| backend | `gtfs-realtime-bindings` + `protobuf` | Feed GTFS-RT em `.pb` (bônus) | Só JSON |
| backend | `pyyaml` | Limiares do detector em `config.yaml` | JSON |
| frontend | `leaflet` + `react-leaflet` | Mapa do alerta no operador (o mapa nunca é a única fonte de informação) | Sem mapa |

**Recomendação:** aprovar todas. `pandas` fica só nos scripts, se alguém quiser.

### P-6 · Pastas novas
- **Backend:**
  - `backend/app/nucleo/`: leitura, limpeza, traçado e replay, usados por previsão, eventos e triagem;
  - `backend/app/publicacao/`: GTFS-RT.
  - Alternativa sem pasta nova: colocar o núcleo dentro de `previsao/` e importar de lá (funciona, mas acopla).
- **Frontend:** rotas `app/painel/[stopId]/` (painel do ponto) e `app/placar/`. As telas do operador ficam todas dentro de `app/operador/`.
- **Recomendação:** aprovar `nucleo/` e `publicacao/` e as duas rotas.

### P-7 · Replay por sessão
- **Problema:** os jurados testam ao mesmo tempo. Um replay global compartilhado faria o "modo caos" de um jurado bagunçar a tela do outro.
- **Opções:** (a) um replay global em loop; (b) um replay por sessão de operador, guardado em memória no backend e limitado a ~10 sessões.
- **Recomendação:** (b). Os cenários da demo são de uma linha só (~11 mil registros), então cabe na memória do Railway.

### P-8 · Dados no deploy
- **Problema:** `data/` fica fora do Git, e o deploy precisa de GTFS, exemplos e caso adicional.
- **Proposta:** `backend/scripts/baixar_dados.py` baixa os arquivos do repositório público da organização no build do Railway e gera as tabelas pré-calculadas em `data/`. O caso principal e o histórico bruto ficam só na máquina de quem gera os CSVs.
- **Recomendação:** aprovar.

### P-9 · Formato dos CSVs de entrega
- **Proposta:** **não mudar nada.** Os CSVs saem exatamente com as colunas dos modelos oficiais. Os campos extras (custo em espera, parecer do advogado, nível de comunicação) ficam só no Supabase.
- **Não precisa de aprovação.** Fica registrado para ninguém mexer.

---

## 2. O desafio em uma página

A fonte completa está em `docs/desafio/`. O essencial:

- **A dor:** a SMTR tem o planejado (GTFS) e o realizado (GPS a cada ~10 s), mas não cruza os dois em tempo real. Atrasos, viagens que não saíram e desvios só são apurados em D+1 ou H+3. O passageiro vê horário de tabela.
- **Os três níveis e as metas da Prefeitura:**

| Nível | O que é | Meta |
|---|---|---|
| 1. Previsão de chegada | Previsão por veículo e ponto | Erro ≤ 2 min em 90% dos casos |
| 2. Detector de eventos | Atraso, viagem que não saiu, desvio, comboio, buraco, com evidência | Alerta em ≤ 2 min |
| 3. Agente de triagem | Modelo diferente do detector; humano aceita, rejeita ou ajusta | 85% de concordância |

  O bônus é o feed GTFS-realtime.
- **Entregas obrigatórias:**
  - deploy público testável sem ajuda (só `localhost` desclassifica);
  - `entregas/previsoes-caso-principal.csv` (42.480 pedidos) e `entregas/previsoes-caso-adicional.csv` (226 pedidos), **sem nenhum pedido em branco**;
  - repositório público com README.

  `eventos.csv` e `decisoes.csv` são opcionais, mas pesam.
- **Desclassifica:**
  - sem deploy;
  - resultado fixo no código fingindo ser ao vivo;
  - código anterior às 10h;
  - tentar descobrir as datas reais dos casos ou baixar as chegadas deles pela API.
- **Rubrica:**

| Critério | Peso |
|---|---|
| Impacto Real | 30 |
| Fluxo Agêntico | 20 |
| Produto | 15 |
| Engenharia | 15 |
| Ideia | 10 |
| Apresentação | 10 |

  O usuário, na trilha Prefeitura, é o cidadão e o servidor que opera o serviço.
- **O que conta como agêntico:**
  - o agente decide os passos e usa ferramentas de verdade;
  - há vários agentes, um revisando o outro;
  - o agente pede confirmação humana e registra a resposta.

  **Não conta:** chat em cima de um prompt, sequência fixa de prompts, IA que só gera o texto da tela.
- **Réguas da previsão no caso principal:**
  - linha de base: 41,4%;
  - regra de bolso de 1,3 min por ponto, sem GPS: **46,0%**. Abaixo disso, o protótipo não está usando os dados.

  Linha de base nos exemplos: 629 = 45,2%, 557 = 38,3%, 483 = 26,1%, 867 = 46,9%, 863 = 42,6%. Caso adicional (371) = 29,0%.

---

## 3. A ideia: No Ponto

**Em uma frase:** No Ponto é a central de inteligência que a SMTR não tem. Faz três coisas:
- prevê a chegada com faixa e confiança, **falada em voz alta para quem não enxerga a tela**;
- detecta o que saiu do planejado em minutos e diz quanto isso custa em espera;
- usa agentes para investigar cada alerta antes que um humano assine o aviso que vai ao ponto e ao feed GTFS-RT.

**O Moovit não é concorrente, é canal.** O edital diz que o feed GTFS-RT existe para alimentar Moovit e Google Maps. O Moovit mostra o que recebe. Nós produzimos a informação na fonte, e o código fica com a Prefeitura. Não digam que somos "mais precisos que o Moovit": não existe número público dele no Rio.

### Usuários

| Usuário | Hoje | Custo |
|---|---|---|
| Operadora do CCO da SMTR (mais de 200 servidores afetados, segundo o edital) | Apuração em D+1 ou H+3, sem base de alertas | A falha vira informação depois que o passageiro já esperou |
| Passageiro (cerca de 3 milhões por dia) | Tabela, que em 485 de 494 linhas é só um intervalo | Espera sem saber, sem aviso |
| **Passageiro cego ou com baixa visão** | Não vê o letreiro do ônibus nem o app | Depende de perguntar a estranhos se "o ônibus é o dele" |
| Fiscalização da SMTR | Apuração posterior | Problemas de GPS e de quilometragem só aparecem no dia seguinte |

**Personas do pitch:**
- **Ana**, operadora do CCO num sábado, com 300 linhas e nenhuma tela que mostre onde o serviço falha agora.
- **Seu José**, cego, no ponto da Saens Peña, que aperta "Ouvir" e escuta: *"Linha 629, próximo em 4 a 7 minutos. Aviso: a linha está com intervalo maior que o normal."*

### Diferenciais (o que os outros times não vão ter)

| # | Diferencial | Prioridade |
|---|---|---|
| 1 | **Acessibilidade de verdade:** previsão e avisos lidos em voz alta, leitor de tela, teclado. Os textos do agente já nascem "faláveis" (regra de `docs/acessibilidade.md`) | **P0** (já é regra) |
| 2 | **Previsão honesta:** faixa + confiança em palavras ("previsão firme", "pode variar") | P1 |
| 3 | **Frota como sensor:** qualquer ônibus que acabou de passar num trecho corrige a previsão de todos os que vão passar por ali | P1 |
| 4 | **Custo em espera:** cada alerta mede quantos minutos extras cada pessoa espera no ponto. A fila do CCO é ordenada por isso | P1 |
| 5 | **Agente que investiga com ferramentas** + **advogado do diabo** (outro modelo) tentando derrubar a recomendação | Triagem P0, advogado P1 |
| 6 | **Mensagem por ponto afetado** com **linha alternativa** e **ação operacional** sugerida ("segure o ônibus da frente 2 min") | P1 |
| 7 | **Modo caos:** o jurado cria um incidente e vê o sistema reagir ao vivo. É a prova de que não é resultado fixo | P1 |
| 8 | **Placar ao vivo:** regra de bolso × linha de base × No Ponto × o que aconteceu | P1 |
| 9 | **Painel do ponto:** letreiro de LED em tela cheia, com alto contraste e botão Ouvir | P1 |
| 10 | **Vigias por conversa:** "me avisa se a 371 ficar 15 min sem passar no Largo do Tanque" | P1 |
| 11 | **Autoauditoria:** a previsão confere o próprio erro e avisa "estou errando mais nesta linha agora" | P2 |
| 12 | **Fiscalização:** qualidade do GPS e quilometragem planejada × rodada, por consórcio | P2 |
| 13 | **"Quando sair de casa":** "saia agora: 85% de chance de pegar o próximo" | P2 |
| 14 | **Engenheiro de regras:** um agente propõe limiares novos e testa no histórico antes da aprovação | P2 |
| 15 | **Boletim do dia** escrito pelo agente, no lugar da apuração D+1 | P2 |
| 16 | *Desvio publicado (Trip Modifications):* fica no pitch como próximo passo | Stretch |

**Visão para o pitch (30 segundos, sem construir):** o mesmo motor serve para BRT, VLT e vans, e para qualquer cidade com GTFS (o edital pede replicabilidade).

---

## 4. Visão geral

```
                ┌──────────────────── backend (FastAPI, Railway) ─────────────────────┐
 GTFS + GPS     │ nucleo/: limpeza · disponivel_em(T) · traçado · passagens · replay   │
 (data/, baixado│        │                         │                                   │
  no build)     │        ▼                         ▼                                   │
 Histórico ───▶ │ previsao/: trechos p10/p50/p90 × frota como sensor × ritmo          │
 (tabelas)      │            faixa · confiança · autoauditoria · quando sair            │
                │        │                                                             │
                │        ▼                                                             │
                │ eventos/: regras (config.yaml) · custo em espera · vigias ·          │
                │           quilometragem · qualidade GPS                              │
                │        │                                                             │
                │        ▼                                                             │
                │ triagem/: agente com ferramentas (Claude Sonnet) → advogado (Haiku)  │
                │           → recomendação + textos falados por ponto + ação           │
                │        │                                                             │
                │ routes/ + guards.py (auth Supabase, rate limit, validação)           │
                └────────┬───────────────────────────────┬────────────────────────────┘
                         ▼                               ▼
          Supabase (Postgres + Auth)          publicacao/: GTFS-RT JSON e .pb
          eventos, triagens, decisões...      (só alertas aprovados)
                         ▲
                         │ decisão: aceitar / rejeitar / ajustar (nome + horário)
                ┌────────┴──────────── frontend (Next.js, Vercel) ─────────────────────┐
                │ /            passageiro: previsão + Ouvir + quando sair (aria-live)   │
                │ /operador    CCO: fila, investigação, advogado, decisão, caos, vigias │
                │ /painel/[id] letreiro do ponto (alto contraste + Ouvir)               │
                │ /placar      regra de bolso × linha de base × No Ponto × realidade    │
                └──────────────────────────────────────────────────────────────────────┘
```

**Princípios:**
- O código calcula. O agente decide, lendo só o JSON das ferramentas sobre um alerta, nunca os arquivos brutos.
- Só alerta aprovado pela operadora chega ao passageiro.
- Toda ideia nova é uma função, uma ferramenta ou uma tela, nunca um serviço novo.

---

## 5. Dados essenciais

O detalhe completo está em `docs/desafio/dados.md` e `docs/desafio/chegadas.md`.

### 5.1 Arquivos (repositório da organização, pasta `mobilidade/`)

| Pasta | Conteúdo |
|---|---|
| `historico/` | 3 sábados (07, 14 e 21/11), rede inteira, 10h–11h30 (13:00–14:30Z), ~1,2 milhão de registros por dia, e as chegadas observadas (222.870 no total) |
| `exemplos/linha-{629,557,483,867,863}/` | 90 min de uma linha em 21/11 + pedidos + chegadas + `guia.md`. Pedidos às 10h20, 10h30, …, 11h10. **Melhores cenários para a demo e a validação** |
| `caso-adicional/` | Linha 371, sábado A: 8.055 registros, 226 pedidos |
| `caso-principal/` | Rede inteira em 2 sábados (A = 03/01/2026, B = 10/01/2026, **datas trocadas**), 42.480 pedidos. **Todos feitos às 14:10:00Z**, e o GPS termina antes |
| `referencias/gtfs_schedule.zip` | GTFS (`stop_times.txt` tem 85 MB: pré-calcular) |
| `scripts/` | Leitura, linha de base, `avaliar_previsao.py`, `chegadas_observadas.py` (reaproveitar: `carrega_gtfs`, `projeta`, `pontos_no_shape`, `chegadas`, `posicoes`) |

Os veículos dos casos foram recodificados (`SA-…`, `SB-…`). **Aprendam por linha, trecho e horário, nunca por veículo.**

### 5.2 Campos que enganam
- `servico`, `stop_id`, `id_veiculo` e `shape_id` são **texto** (`006`).
- `velocidade` tem unidade desconhecida, 31% de zeros e valores até 999: não confiar.
- `trip_id` só existe no GTFS em 16% dos registros. **A ligação é `shape_id` → `trips.txt` → `stop_times.txt` → `stops.txt`** (o `shape_id` é válido em 78%).
- `direction_id` é nulo em 92%.
- 485 de 494 linhas são por frequência (`frequencies.txt`: `trip_id, start_time, end_time, headway_secs`). Sábado = `service_id` `S_REG`.
- `routes.txt.agency_id` → `agency.txt` dá o consórcio (Internorte, Intersul…).

### 5.3 Regra do instante (`disponivel_em`)
Um registro vale em `T` se `datetime < T` **e** `minuto_utc < T` truncado ao minuto. Uma função só, com teste, usada por todos os módulos (é a regra que já está em `docs/boas-praticas.md`).

### 5.4 Limpeza
| Problema | Tamanho | Ação |
|---|---|---|
| Repetido idêntico | 0,7% | Descartar |
| Mesmo veículo e `datetime` | 4,1% | Ficar com um |
| Relógio ~3 h errado | 0,4% | Se `minuto_utc − datetime` ≈ 3 h ±10 min: somar 3 h e marcar |
| Reenviado antigo | presente | Se `datetime < minuto_utc − 10 min`: só histórico, nunca posição atual |
| `datetime` no futuro | raro | Se `> minuto_utc + 2 min`: descartar |
| Fora do município | 0,2% | Descartar fora de lat [−23,10; −22,74], lon [−43,80; −43,09] |
| Sem `shape_id` | 22% | Inferir entre os shapes da mesma `servico` (menor afastamento e progresso crescente). Se nada ficar < 60 m: "sem traçado" |
| Fora do traçado > 60 m | 7% | Vai para o detector (desvio ou erro de GPS) |
| Troca de `servico` | 225 veículos | Segmentar por trecho |

### 5.5 Como o gabarito é calculado (o que a previsão precisa acertar)
- Os registros são projetados no traçado e os que ficam a mais de 60 m são ignorados.
- Entre dois registros seguidos, com no máximo 90 s e 1.500 m de distância, cada ponto no meio ganha uma chegada interpolada.
- Um recuo de mais de 400 m inicia uma nova volta.
- A nota é a % de erros ≤ 2 min, entre os pedidos em que o veículo chegou em até 20 min. Ninguém sabe quais são, então **respondam todos**.

---

## 6. Estrutura (adaptada a `docs/estrutura-de-pastas.md`)

```
builders-day/
├── CLAUDE.md · README.md · .env.example · .githooks/ · docs/
├── entregas/                         # os 4 CSVs, formato oficial exato (P-9)
├── data/                             # fora do Git; gerado por backend/scripts/baixar_dados.py (P-8)
├── backend/
│   ├── requirements.txt              # fastapi, uvicorn, pydantic, numpy, anthropic, psycopg[binary], pyyaml, gtfs-realtime-bindings, protobuf, pytest (P-5)
│   ├── app/
│   │   ├── main.py                   # API, CORS só para o domínio do frontend, rotas
│   │   ├── guards.py                 # auth Supabase (operador), rate limit, validação
│   │   ├── db.py                     # acesso ao Postgres (consultas parametrizadas)
│   │   ├── routes/                   # previsao.py, eventos.py, triagem.py, replay.py, publicacao.py, fiscalizacao.py
│   │   ├── nucleo/                   # (P-6) dados.py, tracado.py, passagens.py, replay.py, chegadas_oficial.py (cópia do script da organização)
│   │   ├── previsao/                 # historico.py, modelo.py, autoauditoria.py, quando_sair.py
│   │   ├── eventos/                  # regras.py, config.yaml, impacto.py, vigias.py
│   │   ├── triagem/                  # provedor.py, ferramentas.py, agente.py, advogado.py, guarda.py, vigias_llm.py, engenheiro.py, boletim.py
│   │   └── publicacao/               # (P-6) gtfsrt.py
│   ├── scripts/                      # baixar_dados.py, construir_tabelas.py, gerar_previsoes.py, validar_exemplos.py, exportar_csvs.py
│   └── tests/                        # test_disponivel_em.py, test_previsao_exemplo.py, test_regras.py
└── frontend/
    ├── app/
    │   ├── page.tsx                  # passageiro: linha + ponto → previsão, Ouvir, quando sair
    │   ├── operador/                 # login + CCO (fila, alerta, decisão, caos, vigias, engenheiro, boletim, fiscalização)
    │   ├── painel/[stopId]/page.tsx  # (P-6) letreiro do ponto
    │   └── placar/page.tsx           # (P-6) placar
    ├── components/                   # RelogioSimulado, BotaoOuvir, CartaoAlerta, MapaAlerta...
    └── lib/api.ts                    # único lugar que chama o backend
```

- **Variáveis de ambiente**, em `.env.example`, só com nomes:
  - backend (Railway): `ANTHROPIC_API_KEY`, `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `FRONTEND_ORIGIN`;
  - frontend (Vercel): `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` (a anon key é pública por desenho).
- **Nenhuma chave de IA ou service role no frontend.**

---

## 7. Núcleo (`backend/app/nucleo/`)

- `dados.py`:
  - `ler_gps(caminho)` lê `.xz`, `.gz` ou texto;
  - `disponivel_em(reg, T)`;
  - `limpar(regs) -> (regs, relatorio_qualidade)`, que conta por veículo: % relógio corrigido, % reenviado, % sem traçado, % fora do traçado, segundos desde o último registro.
- `tracado.py`:
  - `carregar_rede(gtfs_zip, cache="data/rede.pkl")` devolve `Rede`, com stops, `pontos_por_shape[shape] = [(n, stop_id, nome, dist_m)]` via `pontos_no_shape`, shapes, `info_shape`, `shapes_por_servico`, `servicos_por_ponto` (para as linhas alternativas), headway de sábado por shape e hora, e consórcio por servico;
  - `estado_veiculos(regs_ate_T, T, rede)` devolve `EstadoVeiculo`: servico, shape (informado ou inferido), `dist_m` monótona via `projeta(prev=…)`, afastamento, `t_ultimo`, velocidade calculada pelo avanço no traçado, `parado_desde`, `no_terminal` (dist < 300 m e parado) e os próximos pontos.
- `passagens.py`: `passagens_ate(regs_ate_T, T, rede)` aplica `chegadas()` do script oficial **só ao que está disponível em T**, incrementalmente por veículo.
- `replay.py`: classe `Replay`, com cenário, `T`, velocidade, `avancar()`, `registros_ate_T()`, `aplicar_caos()` e `ctx`. Os ticks são de 30 s simulados. Uma instância por sessão de operador (P-7), com no máximo 10 e expiração após 30 min parada.

---

## 8. Nível 1 · Previsão (`backend/app/previsao/`)

**Tabela de trechos (`historico.py`):**
- Das chegadas históricas, pares consecutivos por veículo e shape dão `dt`. Descartar `dt ≤ 0` ou `> 30 min`.
- Chaves: (shape, A, B, faixa de 30 min) → (shape, A, B) → **(A, B) em qualquer linha** (pista compartilhada).
- Guardar p10, p50, p90 e n, mais a velocidade mediana por shape.
- **Validação honesta:** a tabela feita só com 07 e 14/11 é medida em 21/11 (os exemplos). Os CSVs finais usam os 3 dias.

**Recurso, do mais específico ao mais geral (o primeiro com n ≥ 5):**
1. trecho × shape × faixa;
2. trecho × shape;
3. trecho × qualquer linha;
4. distância ÷ velocidade do shape;
5. 1,3 min por ponto.

**`prever(T, id_veiculo, stop_id, ctx) -> Previsao(chegada, p10, p90, confianca, nivel)`:**
```
sem estado ou sem traçado → T + 1,3 min × posição do ponto entre os próximos 15   (nunca em branco)
pos = dist_m + avanço desde t_ultimo × velocidade típica (limitado ao próximo ponto + 200 m)
no_terminal → espera_partida = min(10 min, max(0, headway − tempo desde a última partida))
tempo = fração restante do trecho atual × t(atual) + Σ t(k) até o ponto
t(k) = típico(k) × fator(k),  fator = w_v(h)·r_veiculo + w_f(h)·r_frota(k) + (1 − w_v − w_f)
   r_veiculo = mediana(real ÷ típico) nos últimos 2–3 trechos do veículo (encolhido para 1 com n pequeno)
   r_frota(k) = mediana(real ÷ típico) de QUALQUER veículo no trecho k nos últimos 15 min   ← frota como sensor
   fator limitado a [0,5; 3]; w_v cai com o horizonte h; pesos calibrados por grade nos 5 exemplos
chegada = T + espera_partida + tempo
```

**Faixa e confiança:**
- Faixa = p50 ± raiz da soma dos (p90 − p50)², escalada pelo fator.
- Confiança alta/média/baixa: cai um nível a cada um destes casos: GPS com mais de 90 s, recurso ≥ 3, horizonte > 10 min, veículo no terminal, linha em desconfiança.
- Na tela e na voz, a confiança vira palavras: "previsão firme", "pode variar", "pouca informação".

**Autoauditoria (`autoauditoria.py`, P2):**
- Cada previsão do replay é conferida quando a passagem real aparece.
- Se a linha fica com menos de 50% ≤ 2 min nas últimas 30 previsões, ela entra em modo desconfiança: a confiança baixa e o evento `qualidade_previsao` é gerado.

**Quando sair (`quando_sair.py`, P2):** "estou a N min do ponto" → P(chegada do próximo > T + N), interpolando entre p10, p50 e p90. Devolve a frase pronta para tela e voz.

**Scripts:**
- `backend/scripts/gerar_previsoes.py` gera `entregas/previsoes-caso-principal.csv` e `entregas/previsoes-caso-adicional.csv`:
  - colunas `feita_em,id_veiculo,stop_id,chegada_prevista`, em UTC com `Z`, ids como texto;
  - **o script falha se sobrar linha vazia**;
  - processa o caso principal por linha com `multiprocessing`.
  - A v1 sai até 14h15; a v2, com frota como sensor e calibração.
- `backend/scripts/validar_exemplos.py`: roda os 5 exemplos com `avaliar_previsao.py` e imprime linha | base | No Ponto | ≤ 5 | 5–10 | 10–20. Anotar as melhoras em `docs/decisoes.md` (regra de `boas-praticas.md`).

---

## 9. Nível 2 · Detector (`backend/app/eventos/`)

O detector roda a cada 30 s simulados. São regras puras, com limiares em `config.yaml` e nome versionado na coluna `modelo_detector` (ex.: `regra-buraco-v1`).

| Tipo | Dispara quando | Confiança inicial |
|---|---|---|
| `comboio` | Mesmo servico e shape passam no mesmo ponto com < 2 min de diferença, e o headway planejado é ≥ 6 min | 0,7 (0,85 se persistir por ≥ 3 pontos) |
| `buraco` | Tempo desde a última passagem > 2× a mediana da última hora (ou 2× o planejado, se houver < 3 passagens) **e** nenhuma chegada prevista em 10 min. **Dispara com o buraco aberto** | 0,6 (sobe se ≥ 3 pontos seguidos) |
| `atraso` | Últimos 3 trechos acima do p90, com ≥ 5 min além do típico | 0,6. A descrição diz "via lenta" se os vizinhos também estão lentos; "veículo" se não |
| `desvio` | > 150 m do traçado por ≥ 3 min ou ≥ 5 registros, com GPS recente | 0,4 (0,75 se ≥ 2 veículos no mesmo trecho) |
| `viagem_nao_realizada` (P2) | Partidas planejadas > partidas vistas nos 3 primeiros pontos do shape | 0,35 |
| `gps_mudo` (P2) | > 5 min sem registro no meio do traçado | 0,5, interno (vai para a fiscalização) |
| `vigia` (P1) | Condição de um vigia criado pela operadora (seção 10.5) | 0,8 |

**Regras gerais:**
- Um evento aberto por tipo, linha, shape e trecho. Ele é atualizado, não duplicado.
- Guardar `inicio_evidencia` e `latencia_s`, que provam a meta de 2 min.
- Conferir com os números de comboios e buracos dos `guia.md`.

**Custo em espera (`impacto.py`, P1, prioridade da fila):**
- Fórmula clássica: E[W] = E[H²] / (2·E[H]) = (E[H]/2)·(1 + CV²).
- `custo_espera_min = espera observada (intervalos da última hora + o intervalo aberto até a próxima chegada prevista) − headway planejado / 2`, por pessoa no ponto.
- Não temos demanda, então **nunca multiplicar por passageiros**.

**Quilometragem e qualidade (`impacto.py`, P2):**
- km planejado = partidas (headway) × comprimento do shape.
- km rodado = soma do avanço positivo no traçado.
- Mostrar por servico e consórcio, junto com a qualidade do GPS.
- Linguagem: **"sinal para a fiscalização"**, nunca "multa".

---

## 10. Nível 3 · Agentes (`backend/app/triagem/`)

### 10.1 Provedor e custo
- `provedor.py`: `chamar(modelo, sistema, mensagens, ferramentas)`. Esconde o fornecedor e lê a chave só do ambiente.
- Triagem só de eventos novos ou alterados, no máximo 6 chamadas de ferramenta, cache por evento e versão, timeout de 30 s. Em caso de falha, o evento vai à fila com "triagem indisponível".
- **A triagem roda no backend, disparada pelo detector.** O endpoint que chama IA nunca é público (regra de `seguranca-lgpd.md`).

### 10.2 Ferramentas (`ferramentas.py`)
Todas só enxergam o que existe em `T` e devolvem JSON pequeno.

| Ferramenta | Devolve |
|---|---|
| `ver_evento(id)` | Tipo, linha, pontos, evidência, confiança, custo em espera |
| `trajeto_veiculo(id_veiculo, minutos=10)` | Últimos registros limpos (dist_m, afastamento, flags) |
| `vizinhos_da_linha(servico, shape_id)` | Outros veículos: posição, último GPS, próxima chegada nos pontos do evento |
| `normal_do_trecho(stop_a, stop_b, hora)` | p10, p50, p90, n |
| `passagens_no_ponto(stop_id, minutos=60)` | Passagens, intervalos, mediana |
| `proxima_chegada(servico, stop_id)` | Previsão N1 com faixa |
| `planejado(servico, hora)` | Headway e partidas esperadas |
| `qualidade_gps(id_veiculo)` | Idade do GPS, % relógio corrigido, % fora do traçado |
| `linhas_alternativas(stop_id, destino)` | Linhas que param no ponto e passam pelo destino (GTFS), com próxima chegada |
| `custo_espera(id)` | Custo por ponto afetado |
| `decisoes_parecidas(tipo, servico, k=5)` | Decisões humanas parecidas, **sem o nome do operador** (LGPD: nada de dado pessoal no prompt) |
| `buscar_ponto(nome, servico=None)` | stop_ids candidatos (para vigias) |
| `backtest_regra(tipo, parametros, dia)` | Contagem de eventos no histórico, exemplos, persistência (para o engenheiro) |

### 10.3 Agente de triagem (`agente.py`, P0, Claude Sonnet)
O modelo escolhe as ferramentas que chama. A saída é JSON validado com pydantic:
```json
{
  "id_evento": "ev-0042",
  "confianca_triagem": 0.78,
  "recomendacao": "avisar",
  "nivel_comunicacao": "aviso_ativo",
  "mensagens_por_ponto": [
    {"stop_id": "4124O00003C0", "texto": "Linha 371, sentido Praça Seca. Próximo ônibus em cerca de 22 minutos. A linha 383 passa aqui em 4 minutos e também vai à Praça Seca."}
  ],
  "acao_operacional": {"tipo": "segurar_veiculo", "id_veiculo": "SA-00933", "stop_id": "4124O00003C0", "minutos": 2, "motivo": "comboio seguido de buraco de 24 minutos"},
  "justificativa": "Intervalo aberto de 24 min, 3 vezes a mediana; nenhum veículo previsto antes de 22 min; GPS dos vizinhos recente.",
  "ferramentas_usadas": ["ver_evento", "passagens_no_ponto", "vizinhos_da_linha", "linhas_alternativas"],
  "modelo_triagem": "claude-sonnet-5-5"
}
```
- `recomendacao` ∈ {`avisar`, `nao_avisar`}.
- `nivel_comunicacao` ∈ {`nenhum`, `alerta_generico` (Service Alert), `aviso_ativo` (aos afetados; o WhatsApp citado no edital fica como próximo passo)}.
- `acao_operacional` ∈ {`segurar_veiculo`, `verificar_veiculo`, `nenhuma`}.

**Política (prompt de sistema):**
1. Avisar só quando muda a vida de quem está no ponto. Comboio sem buraco atrás → `nao_avisar`.
2. GPS ruim → confiança baixa → `nao_avisar` + `verificar_veiculo`.
3. **Texto falável** (regra de `acessibilidade.md`): até 140 caracteres, números por extenso para a voz ("4 minutos", nunca "00:04"), hora do Rio, sem siglas nem jargão ("headway", "shape"), linha e sentido no começo. Sempre com a próxima chegada e, se houver, a alternativa.
4. Uma mensagem por ponto afetado.
5. Confiança < 0,5, ou advogado discordando com força ≥ 0,6 → `precisa_olho_humano` (topo da fila).
6. Usar `decisoes_parecidas` como exemplos (retroalimentação).

**Guarda (`guarda.py`, em código):** todo número do texto precisa aparecer no retorno de alguma ferramenta. Se não aparece, o código devolve ao agente uma vez. Na segunda falha, o evento vai sem texto e com `precisa_olho_humano`. **O log de passos** (ferramenta, entrada e resumo da saída) é gravado para a tela "O que o agente investigou".

### 10.4 Advogado do diabo (`advogado.py`, P1, Claude Haiku: outro modelo)
Tem as mesmas ferramentas e a missão de **derrubar** a recomendação com evidência (GPS ruim? voltou ao traçado? a alternativa existe?). Devolve `{concorda, forca, argumento, ferramentas_usadas, modelo}`. A tela mostra os dois lados.

### 10.5 Vigias por conversa (`vigias_llm.py`, P1)
- Texto da operadora → o agente resolve o ponto com `buscar_ponto` → devolve JSON `{tipo: sem_passagem|atraso_acima|comboio_em|afastamento, servico, stop_id, limite}`.
- **Se houver ambiguidade, pergunta à operadora** qual é o ponto, antes de salvar.
- Os vigias confirmados são avaliados pelo detector a cada ciclo.

### 10.6 Engenheiro de regras (`engenheiro.py`, P2)
- Com ≥ 3 rejeições seguidas de um tipo (ou a pedido), propõe novos limiares e roda `backtest_regra` nos sábados históricos ("41 → 17 comboios em 21/11").
- A operadora aprova. A aprovação grava uma nova versão da regra (`regra-comboio-v2`).

### 10.7 Boletim do dia (`boletim.py`, P2)
Um botão gera um relatório em markdown com as linhas mais afetadas por custo em espera, eventos confirmados × rejeitados, avisos publicados, fiscalização e mudanças de regra. Todo número vem do banco (a guarda vale aqui também).

---

## 11. Decisão humana, banco e LGPD

**Supabase (Postgres)**, tabelas:
- `eventos`: colunas do modelo oficial + `inicio_evidencia`, `latencia_s`, `custo_espera_min`, `status`, `pontos_afetados` (jsonb);
- `triagens`: saída + log de passos;
- `pareceres`;
- `decisoes`: colunas do modelo oficial + `nivel_aprovado`, `acao_aprovada`;
- `vigias`;
- `avisos_publicados`;
- `regras_versoes`;
- `auditoria`.

Todo acesso usa consulta parametrizada em `db.py`.

**Login do operador:** Supabase Auth. O backend confere o token em toda rota de operador (`guards.py`, com `Depends`). Para validar, basta chamar `GET {SUPABASE_URL}/auth/v1/user` com o token. **Conta de demonstração para os jurados**, enviada por canal privado, como o evento pede.

**`POST /operador/decisoes`** recebe `{id_evento, decisao: aceitou|rejeitou|ajustou, texto_final?, nivel?, acao?}`.
- O operador vem do token, guardado só como identificador ("Ana (time)"). A tela avisa que o nome fica registrado para auditoria (LGPD).
- `aceitou` ou `ajustou` + `avisar` → aviso publicado (feed, tela do passageiro, painel, voz).
- A concordância = % de `aceitou` sem ajuste, total e por tipo (meta 85%).

**Exportação:** `backend/scripts/exportar_csvs.py` gera `entregas/eventos.csv` e `entregas/decisoes.csv` com **as colunas oficiais exatas** (P-9). Antes das 17h, alguém do time decide ~20 alertas reais na demo e exporta.

---

## 12. GTFS-RT (`backend/app/publicacao/`, bônus)

- Endpoints públicos, só leitura e com rate limit: `/gtfs-rt/vehicle-positions`, `/gtfs-rt/trip-updates` e `/gtfs-rt/alerts`, em `.json` e `.pb`.
- Trip Updates: chegadas dos próximos 15 pontos. As linhas são por frequência, então usamos o `trip_id` representativo do shape (documentar a limitação).
- Alerts: **só os aprovados**, em pt-BR, com rota e ponto.
- O JSON vem primeiro; o `.pb` depois, se der tempo.

---

## 13. API e guards (`backend/app/routes/`)

| Rota | Guard (`seguranca-lgpd.md`) | Para quê |
|---|---|---|
| `GET /previsao?servico=&stop_id=` | Público + rate limit + validação | Próximos veículos, faixa, confiança em palavras, avisos ativos, **frase pronta para a voz** |
| `GET /quando-sair?servico=&stop_id=&minutos=` | Público + rate limit | Probabilidade + frase falável |
| `GET /painel/{stop_id}` | Público + rate limit | Todas as linhas do ponto + aviso |
| `GET /placar?cenario=` | Público + rate limit | Erro acumulado das três abordagens |
| `GET /gtfs-rt/*` | Público + rate limit | Feeds |
| `GET /replay/publico` | Público | Relógio do replay público (usado pelas telas públicas) |
| `POST /operador/replay` {cenario, velocidade, acao} | Operador | Replay da sessão |
| `GET /operador/alertas` | Operador | Fila ordenada por custo em espera |
| `GET /operador/alertas/{id}` | Operador | Evidência, passos do agente, parecer, mapa |
| `POST /operador/decisoes` | Operador | Decisão |
| `POST /operador/caos` | Operador | `remover_veiculo`, `segurar_trecho`, `desviar` a partir do T da sessão |
| `POST /operador/vigias` / `.../confirmar` | Operador (chama IA) | Vigias |
| `POST /operador/engenheiro/propor` / `.../aprovar` | Operador (chama IA) | Regras |
| `POST /operador/boletim` | Operador (chama IA) | Relatório |
| `GET /operador/fiscalizacao` | Operador | km e qualidade |

- Validação: `stop_id` e `servico` são texto curto com padrão restrito.
- CORS só para `FRONTEND_ORIGIN`.
- Os erros não mostram stack trace.

**Replay público × replay do operador:** as telas públicas (passageiro, painel, placar) leem um replay público em loop, a 10×. O operador tem a própria sessão, onde o caos só afeta ele (P-7).

**Modo caos:**
- `remover_veiculo` gera buraco;
- `segurar_trecho` congela os veículos num ponto por N min, gerando atraso e comboio;
- `desviar` desloca as posições em 300 m entre dois pontos, gerando desvio.

O caos é registrado em `auditoria` e aparece na tela com o horário simulado.

---

## 14. Frontend (Next.js) e acessibilidade

**Todas as telas** mostram o **relógio simulado** fixo no topo ("Horário simulado: 10:42:30, sábado"). Isso é exigido pelo evento.

1. **Passageiro (`app/page.tsx`): a tela que mais pontua em Impacto.**
   - Selects com `<label>` para linha e ponto, e o resultado numa região `aria-live="polite"`: "Linha 629, sentido Saens Peña. Próximo em 4 a 7 minutos, previsão firme. Depois, em 11 minutos."
   - Botão **"Ouvir"** (`speechSynthesis`, `pt-BR`), com atalho de teclado e um botão "Parar". Os avisos aprovados também são ouvidos.
   - **Quando sair:** "Estou a [6] minutos do ponto" → "Saia agora: 85% de chance de pegar o próximo", também falado.
   - Contraste ≥ 4,5:1, fonte ≥ 16 px, zoom de 200% sem quebrar, a cor nunca é a única pista.
2. **Operador (`app/operador/`, com login).**
   - Topo: relógio simulado, cenário, play/pausa/velocidade, **Modo caos**, concordância.
   - Fila de alertas por custo ("+9 min por pessoa em 7 pontos"), com tipo, linha, idade, confianças e a etiqueta `precisa_olho_humano`.
   - Detalhe do alerta:
     - mapa (Leaflet), **sempre com a mesma informação em texto**;
     - evidência;
     - **"O que o agente investigou"** (passos);
     - recomendação;
     - mensagens por ponto (editáveis, com botão Ouvir para conferir como soam);
     - ação operacional;
     - **parecer do advogado** ao lado.
   - Botões **Aceitar / Rejeitar / Ajustar**, com aviso de LGPD.
   - Abas: Vigias, Engenheiro, Boletim, Fiscalização.
   - A tela inteira funciona só com teclado.
3. **Painel do ponto (`app/painel/[stopId]`)**: letreiro em tela cheia, com alto contraste, letras grandes, todas as linhas do ponto, faixa, aviso rolando e botão Ouvir. É o objeto físico que a Prefeitura poderia instalar.
4. **Placar (`app/placar`)**: em cenário de exemplo, o erro acumulado ao vivo de três abordagens, com a % ≤ 2 min de cada uma:
   - "Regra de bolso (1,3 min por ponto)";
   - "Linha de base oficial";
   - "No Ponto".

   Rotular honestamente: não dizer que a regra de bolso é o Moovit.

**Teste antes de entregar (`acessibilidade.md`):** só teclado; leitor de tela de olhos fechados; Lighthouse. Uma pessoa de fora do time precisa concluir o fluxo do README na primeira tentativa.

---

## 15. Contratos entre as 3 pessoas (combinar já e não mudar sem avisar)

```python
# backend/app/nucleo/dados.py          (Pessoa 1)
def disponivel_em(reg: Registro, T: float) -> bool
def ler_gps(caminho: str) -> list[Registro]
def limpar(regs: list[Registro]) -> tuple[list[Registro], dict]
# backend/app/nucleo/tracado.py        (Pessoa 1)
def carregar_rede(gtfs_zip: str, cache: str = "data/rede.pkl") -> Rede
def estado_veiculos(regs_ate_T, T: float, rede: Rede) -> dict[str, EstadoVeiculo]
# backend/app/nucleo/passagens.py      (Pessoa 1)
def passagens_ate(regs_ate_T, T: float, rede: Rede) -> list[Passagem]   # Passagem(id_veiculo, servico, shape_id, stop_id, n, t)
# backend/app/previsao/modelo.py       (Pessoa 1)
def prever(T: float, id_veiculo: str, stop_id: str, ctx: Contexto) -> Previsao   # Previsao(chegada, p10, p90, confianca, nivel)
def proximas_chegadas(T: float, servico: str, stop_id: str, ctx: Contexto) -> list[Previsao]
# backend/app/eventos/regras.py        (Pessoa 2)
def detectar(T: float, ctx: Contexto) -> list[Evento]
# backend/app/triagem/agente.py        (Pessoa 2)
def triar(id_evento: str, ctx: Contexto) -> Triagem
# backend/app/nucleo/replay.py         (Pessoa 3)
class Replay: T; avancar(segundos); registros_ate_T(); aplicar_caos(...); ctx -> Contexto
# Contexto = rede + estado + passagens + tabela de trechos + db, tudo no T da sessão
```
Todos os horários são epoch UTC internamente e ISO com `Z` nas bordas. A conversão para hora do Rio é **só na tela**.

Até o núcleo ficar pronto (~12h30): a Pessoa 2 usa direto as funções do script oficial nos exemplos, e a Pessoa 3 usa dados falsos no mesmo formato.

---

## 16. Divisão (3 pessoas) e horário

Branches seguindo o `gitflow.md`: `feat/<assunto>` a partir da `main` atualizada, PR com squash. Quem abriu o PR pode fazer o merge. Merge na `main` na ordem da P-3.

| | Pessoa 1 · Dados e previsão | Pessoa 2 · Detector e agentes | Pessoa 3 · Produto, replay e deploy |
|---|---|---|---|
| **P0** | Núcleo + `disponivel_em` com teste; tabela de trechos; previsão com recurso; `gerar_previsoes.py` → **CSVs v1 até 14h15**; `validar_exemplos.py` | Regras (comboio, buraco, atraso, desvio) + `config.yaml`; ferramentas + provedor + **triagem** com guarda e log; tabelas no Supabase; `exportar_csvs.py` | **Deploy mínimo** (Vercel + Railway + Supabase); replay + rotas + guards; tela do operador (fila, detalhe, decisão, login); **tela do passageiro com Ouvir e aria-live**; README |
| **P1** | Frota como sensor + calibração → CSVs v2; faixa e confiança; dados do placar | Custo em espera; advogado (Haiku); mensagens por ponto + alternativa + ação; vigias | Modo caos; placar; painel do ponto; GTFS-RT JSON |
| **P2** | Autoauditoria; quando sair; quilometragem e qualidade | Engenheiro de regras; boletim; viagem não realizada; GPS mudo | Abas P2 do operador; `.pb` |

| Horário | Pessoa 1 | Pessoa 2 | Pessoa 3 |
|---|---|---|---|
| até 11:45 | Contratos, `baixar_dados.py`, leitura | Contratos, `config.yaml`, tabelas do Supabase | **Deploy mínimo no ar** |
| 11:45–12:45 | Núcleo + cache + tabela de trechos | Regras nos exemplos (funções oficiais) | Replay + rotas + guards |
| 12:45–13:15 | Almoço rápido + integração do núcleo | | |
| 13:15–14:15 | Previsão v1 → **CSVs v1 + envio do formulário** | Ferramentas + triagem + banco | Operador: fila, detalhe, decisão |
| 14:15–15:15 | Frota como sensor + calibração → v2 | Custo em espera + advogado + mensagens | Passageiro com voz + modo caos |
| 15:15–16:00 | Faixa, confiança, placar | Vigias + alternativa + ação | Placar + painel + GTFS-RT JSON |
| 16:00–16:30 | P2 (autoauditoria, quando sair, fiscalização) | P2 (engenheiro, boletim) | P2 + teste de acessibilidade |
| **16:30** | **Código congelado**: só correção | | |
| 16:30–17:00 | Decidir ~20 alertas na demo → exportar CSVs | | README final + teste com alguém de fora |
| 17:00–17:15 | Ensaio do pitch | | |
| **17:15** | **Últimos PRs + envio final do formulário** (regra do `gitflow.md`); às 17h20, abrir o deploy numa aba anônima | | |

---

## 17. Prioridades, cortes e riscos

**P0 (nunca cortar):**
- deploy público;
- os 2 CSVs de previsão completos;
- README com fluxo do jurado, o que veio pronto e quais modelos foram usados;
- relógio simulado visível;
- `disponivel_em` no código;
- detector (comboio + buraco no mínimo);
- triagem com ferramentas + decisão humana gravada + `eventos.csv` e `decisoes.csv`;
- **tela do passageiro acessível com Ouvir**.

**Ordem de corte, se apertar:** desvio publicado → `.pb` → boletim → engenheiro → quando sair → fiscalização → autoauditoria → vigias → painel.

| Risco | Ação |
|---|---|
| Caso principal lento | Processar por linha com `multiprocessing`; enviar a v1 com o recurso simples |
| Previsão ≤ 46% | Checar a projeção, os veículos no terminal e o avanço desde o último GPS |
| Memória no Railway | Só `data/rede.pkl` com os shapes dos cenários da demo; replay limitado a 10 sessões |
| LLM lento ou caro | Triagem assíncrona, cache, no máximo 6 ferramentas |
| Parecer "resultado fixo" | Modo caos + log com horário simulado + velocidade ajustável |

---

## 18. README do time (modelo)

```markdown
# No Ponto
**Time:** <nome> · **Integrantes:** <3 nomes> · **Trilha:** Prefeitura do Rio (Desafio 10)

## Problema
A operadora do CCO da SMTR só descobre em D+1/H+3 o que falhou; o passageiro vê horário de tabela (485 de 494 linhas
são só intervalo), e quem não enxerga a tela não tem informação nenhuma. ~3 milhões de passageiros/dia; 200+ servidores (Anexo I).

## Resumo
Prevê chegadas com faixa e confiança (lidas em voz alta), detecta comboio, buraco, atraso e desvio, mede o custo em espera
de cada alerta; um agente investiga, outro contesta, e a operadora aprova cada aviso, publicado em GTFS-RT.

## Como testar
Passageiro (sem login): abra <LINK>, escolha linha <X> e ponto <Y>, aperte "Ouvir" (ou tecla <atalho>).
Operador (login de demonstração enviado em privado): <LINK>/operador → clique no primeiro alerta → veja "O que o agente
investigou" e o parecer do advogado → Aceitar/Rejeitar/Ajustar → o aviso aparece no passageiro e em /gtfs-rt/alerts.json.
Modo caos: "Remover veículo" → o buraco aparece e é triado em até 2 min simulados.

## Resultados (backend/scripts/validar_exemplos.py)
| Linha | Linha de base | No Ponto ≤ 2 min | ≤ 5 | 5–10 | 10–20 |
Latência mediana do alerta; concordância IA × operadora em N decisões. Entregas em entregas/.

## Arquitetura e agentes
Detector por regras (regra-*-v1) → triagem com Claude Sonnet (ferramentas) → advogado com Claude Haiku → operadora.
"Modelo diferente": regras × LLM (o mesmo modelo com outro prompt não atenderia). Decisões voltam como exemplos.
Stack: Next.js (Vercel), FastAPI (Railway), Supabase. IA usada para construir: <ferramentas>.

## Regra do instante
backend/app/nucleo/dados.py::disponivel_em + backend/tests/test_disponivel_em.py

## O que veio pronto
Dados e scripts da organização (SMTR, Prefeitura do Rio de Janeiro), com funções de chegadas_observadas.py em
backend/app/nucleo/chegadas_oficial.py; bibliotecas listadas em requirements.txt e package.json.

## Limitações e próximos passos
Nota atual X% (meta 90%); eventos são candidatos; sem dado de demanda (custo por pessoa no ponto);
Trip Updates com trip_id representativo. Próximos: API ao vivo, BigQuery rj-smtr, WhatsApp, Trip Modifications, BRT/VLT/vans, outras cidades.
```

---

## 19. Pitch de 6 minutos (ensaiar para 5:30)

| Tempo | Conteúdo |
|---|---|
| 0:00–0:40 | "A cidade sabe onde está cada ônibus. O passageiro no ponto não sabe quando o próximo chega. E se ele for cego, não sabe nem qual ônibus parou." Ana no CCO; Seu José no ponto |
| 0:40–1:10 | "O Moovit mostra o ônibus. O No Ponto diz à cidade o que está dando errado, quanto custa ao passageiro e o que fazer, e um humano assina cada aviso" |
| 1:10–4:10 | **Demo ao vivo:** modo caos remove um ônibus → buraco detectado → o agente investiga (ferramentas na tela) → o advogado contesta → Ana ajusta e aceita → **o aviso é lido em voz alta na tela do passageiro** e aparece no painel e no feed → placar |
| 4:10–5:00 | Números reais: nota por horizonte contra 41,4% e 46,0%, latência, concordância |
| 5:00–5:30 | O que falta para os 90%; o mesmo motor para BRT, VLT, vans e outras cidades; WhatsApp e API ao vivo |

**Perguntas prováveis do júri:**
- *"Por que não o Moovit?"* Ele consome o que recebe. Entregamos à Prefeitura o feed e a base de eventos, em código aberto.
- *"Modelo diferente?"* O detector é por regras, a triagem é Sonnet e o advogado é Haiku. Está registrado em cada decisão.
- *"Usaram o futuro?"* Mostrar `disponivel_em` e o teste.
- *"E os 90%?"* Nota por horizonte e onde está o erro.
- *"Escala?"* O código calcula 1,8 milhão de registros. O agente só lê o JSON de um alerta.
- *"E a demanda?"* Não temos esse dado, então o custo é por pessoa no ponto. A integração com bilhetagem é próximo passo.

---

## 20. Checklist (17h00)

- [ ] Deploy abre em aba anônima: passageiro sem login, operador com a conta de demonstração
- [ ] Relógio simulado em todas as telas
- [ ] Passageiro funciona só com teclado e com leitor de tela; "Ouvir" fala em pt-BR; Lighthouse sem erro grave
- [ ] `entregas/previsoes-caso-principal.csv`: 42.480 linhas, zero vazias, UTC com Z, ids como texto
- [ ] `entregas/previsoes-caso-adicional.csv`: 226 linhas, zero vazias
- [ ] `entregas/eventos.csv` e `entregas/decisoes.csv` com as colunas oficiais exatas
- [ ] README completo; credenciais de demonstração enviadas em privado
- [ ] Nenhum segredo no repositório nem no frontend; CORS restrito
- [ ] Propostas P-1 a P-9 aprovadas registradas em `docs/decisoes.md`, cada uma com o próximo número D livre
- [ ] Formulário enviado

---

## 21. Prompts para cada pessoa colar no Claude

**Pessoa 1:**
> Leia o `CLAUDE.md` e depois `docs/ideia-no-ponto.md`. Eu sou a Pessoa 1 (dados e previsão). Siga o gitflow (branch `feat/nucleo-dados`). Implemente o núcleo da seção 7 e os contratos da seção 15: `disponivel_em` com teste, leitura, limpeza e `carregar_rede` com cache, reaproveitando `chegadas_observadas.py`. Depois, previsão (seção 8) até `gerar_previsoes.py` produzir os dois CSVs sem nenhuma linha vazia. Rode `validar_exemplos.py` a cada mudança e me mostre a nota por horizonte.

**Pessoa 2:**
> Leia o `CLAUDE.md` e depois `docs/ideia-no-ponto.md`. Eu sou a Pessoa 2 (detector e agentes). Siga o gitflow (branch `feat/detector`). Implemente as regras da seção 9 com `config.yaml`, conferindo com os `guia.md` dos exemplos. Depois, as ferramentas e o agente de triagem da seção 10 (JSON validado, guarda de números, log de passos, textos faláveis) e as tabelas do Supabase da seção 11. Em seguida: custo em espera, advogado, mensagens por ponto e vigias.

**Pessoa 3:**
> Leia o `CLAUDE.md` e depois `docs/ideia-no-ponto.md`. Eu sou a Pessoa 3 (produto, replay e deploy). Siga o gitflow (branch `chore/deploy-minimo`). Primeiro, o deploy mínimo: frontend na Vercel, backend no Railway, Supabase criado, e me dê os links. Depois, replay e rotas com guards (seções 7 e 13) usando dados falsos até a integração, a tela do operador e a tela do passageiro com Ouvir e aria-live (seção 14, regras de `docs/acessibilidade.md`). Depois: modo caos, placar, painel do ponto, GTFS-RT JSON e o README (seção 18).
