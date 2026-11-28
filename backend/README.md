# backend

API, previsão de chegada, detector de eventos e agente de triagem.

Stack: Python 3.12 + FastAPI, deploy no Railway. Ver [../docs/decisoes.md](../docs/decisoes.md) e [../docs/estrutura-de-pastas.md](../docs/estrutura-de-pastas.md).

## Rodar local

Os dados oficiais ficam em `../data/oficial/` (fora do Git):

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/jucmaluco/builders-day-rio.git ../data/oficial
git -C ../data/oficial sparse-checkout set mobilidade
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
.venv/bin/uvicorn app.main:app --reload               # usa o modelo pronto em modelo/
```

O modelo pronto fica versionado em `modelo/modelo-previsao.pkl`. Só retreine quando mudar o código do treino ou os dados, e commite o `.pkl` novo no mesmo PR:

```bash
.venv/bin/python -m scripts.baixar_dados --treino
.venv/bin/python -m scripts.treinar_previsao          # ~4 min, grava modelo/modelo-previsao.pkl
```

## Previsão (Nível 1)

- `GET /` estado: modo padrão (`aovivo` ou `replay`, variável `MODO`) e, para cada modo ligado, o horário (UTC; no replay é simulado). No ao vivo traz também `ultimo_minuto` recebido da SMTR, `veiculos` e `erro`.
- Toda rota de previsão aceita `?modo=aovivo|replay`; sem ele, usa o padrão. O ao vivo busca cada minuto fechado da API da SMTR e começa com os últimos 15 min (leva ~3 min depois de subir). O replay só sobe se o arquivo de GPS existir. Detalhes em D-005.
- `GET /previsao?id_veiculo=SA-02828&stop_id=1014O00094C0&feita_em=2026-01-03T14:10:00Z` quando o veículo chega ao ponto. Sem `feita_em`, usa o agora do modo (real no ao vivo, simulado no replay).
- `GET /previsao/ponto?stop_id=1014O00094C0` próximos veículos no ponto (até 30 min).
- `GET /previsao/linhas/{servico}` sentidos da linha. Cada sentido traz `trajeto` (`[[lat, lng], ...]`, um vértice a cada ~40 m) e cada ponto traz `lat` e `lng`, para o mapa. O ponto fica projetado no traçado, a menos de 80 m do ponto real. Vêm do traçado já guardado no modelo; nada a baixar.
- Em `GET /previsao/ponto`, cada chegada traz `lat` e `lng` do último GPS recebido (mesma regra do instante da previsão). Os campos novos são opcionais: o frontend continua funcionando sem eles.
- `GET /previsao/pontos-proximos?lat=..&lng=..&raio=500&limite=5` pontos de ônibus (de qualquer linha) perto de uma posição, do mais perto para o mais longe, com `metros`.
- `GET /previsao/linhas-perto?origem_lat=..&origem_lng=..&destino_lat=..&destino_lng=..&modo=` linhas que passam a até 1 km da origem e deixam o mais perto possível do destino (até 2,5 km), com caminhada estimada em linha reta. Usada na tela "por linha" quando a pessoa já disse origem e destino.
- `GET /previsao/rotas` sem nada a 600/800 m tenta de novo aceitando 1 km até o ponto e 1,5 km até o destino; aí devolve `raio_ampliado: true`.
- `GET /previsao/rotas?origem_lat=..&origem_lng=..&destino_lat=..&destino_lng=..` **rotas diretas (sem baldeação)** da origem ao destino, com os ônibus que estão chegando, da mais rápida para a mais lenta. Cada rota traz `servico`, `destino`, o ponto de `embarque` e o de `desembarque` (com `metros` a pé), o `trecho` do traçado entre eles e até 3 `onibus` (`minutos_ate_embarque`, `minutos_no_onibus`, `minutos_total` porta a porta, `lat`/`lng`). A pessoa anda a 1,2 m/s, até 600 m na origem e 800 m no destino; o ônibus vale se chega ao embarque depois dela (30 s de margem). O tempo no ônibus é a mesma previsão do Nível 1, para o próprio veículo até o desembarque. Aceita `modo` e `feita_em` como as outras. Fora do município do Rio, responde 422.
  - Toda rota tem `trocas` (0 ou 1) e `pernas`: a lista de trechos de ônibus, cada um com `servico`, `destino`, `embarque`, `desembarque`, `trecho` e `onibus`. Nas rotas diretas há uma perna; os campos de cima são os de sempre.
  - Com `baldeacao=true` entram também as rotas **com uma troca** (duas linhas). A busca é `app/previsao/planejador.py` (D-007): rodadas no estilo RAPTOR pelos traçados, troca a pé até 300 m, espera = metade do intervalo medido no GPS (volta ÷ ônibus no ar). Cada perna usa o ônibus real previsto pelo Nível 1; sem ônibus visível, vem `estimado: true` e `intervalo_min` (e `id_veiculo` vazio). Ranking: porta a porta + 5 min por troca. Cada rota traz `explicacao` em texto simples. Só ônibus municipal (o GTFS não traz BRT nem metrô).

Gerar os CSVs de entrega:

```bash
M=../data/oficial/mobilidade
.venv/bin/python -m scripts.prever_pedidos --modelo modelo/modelo-previsao.pkl \
  --gps $M/caso-principal/gps-sabado-a.jsonl.xz $M/caso-principal/gps-sabado-b.jsonl.xz \
  --pedidos $M/caso-principal/pedidos-de-previsao.csv --saida ../entregas/previsoes-caso-principal.csv
```

Validar: `python3 $M/scripts/avaliar_previsao.py --previsoes ... --pedidos ... --chegadas ...`. Resultados em D-003.
Teste: `.venv/bin/python -m pytest -q tests`.

## Deploy no Railway

O serviço publica sozinho a cada push na `main`. No build, `scripts/baixar_dados.py` baixa só o GPS do replay (commit fixo, SHA-256 conferido); o modelo já vem pronto do Git.

No serviço: **Root Directory** `/backend`, variáveis `DATA_DIR=dados` e `FRONTEND_URL=<url da Vercel>`. Build e start ficam gravados no próprio serviço, porque o Railway não lê o `railway.json` de subpasta; o `railway.json` serve de referência e precisa ficar igual ao serviço.

## Detector e triagem (Níveis 2 e 3)

Detector por regras (`app/eventos/regras.py`): **comboio** (`regra-comboio-v1`), **buraco** (`regra-buraco-v1`) e **desvio** (`regra-desvio-v1`: ônibus que estava no traçado e saiu dele por mais de 150 m, por pelo menos 3 min e 5 registros, andando e com GPS de até 2 min; confiança 0,4 com um ônibus só, 0,75 quando outro ônibus da linha saiu no mesmo lugar nos últimos 15 min, 0,3 se está a mais de 3 km) e **atraso** (`regra-atraso-v1`: nos últimos 3 ou 4 trechos ponto a ponto, fora do começo do traçado, o ônibus levou pelo menos 5 min e 1,5 vez a mais que o tempo típico do modelo do Nível 1; confiança 0,7 quando os outros ônibus nos mesmos trechos estão no tempo normal, "parece o veículo"; 0,5 quando eles também estão lentos, "parece a via", que fica no `eventos.csv` mas não gasta triagem).

A API roda o detector (`app/eventos/`) a cada 30 s do replay e manda cada evento com confiança ≥ 0,6 para o agente de triagem (`app/triagem/`), em segundo plano. Tudo fica em `DATA_DIR/registro/*.jsonl` e, com `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY`, também no Supabase, de onde a API relê ao subir (`app/registro.py`). Tabelas em `migrations/` (colunas de `eventos.csv` e `decisoes.csv`, RLS sem política: só a service role acessa). Aplicar: `psql "$SUPABASE_DB_URL" -f migrations/001_registro.sql`.

- Depois da triagem (Claude Sonnet 5.5), um **revisor com outro modelo** (Claude Haiku 5.5, `app/triagem/revisor.py`) tenta derrubar a recomendação com as mesmas ferramentas. Discordância com força ≥ 0,6 põe o alerta como `precisa_olho_humano`. Modelos trocáveis por `MODELO_TRIAGEM` e `MODELO_REVISOR`.
- `GET /eventos` (operador): fila de alertas já triados, com o parecer da IA, o parecer do revisor e os passos que cada agente seguiu.
- `POST /triagem/{id_evento}` (operador) `{"decisao_humana": "aceitou|rejeitou|ajustou", "texto_final": "..."}`: registra a decisão. O operador vem do login.
- `GET /avisos?servico=371&stop_id=...` (**público**, com rate limit): avisos que a operadora aceitou ou ajustou para a linha, nos últimos 30 min, primeiro os do ponto pedido. Rejeitado ou sem decisão nunca aparece. Vem do replay (`"modo": "replay"`).
- **Modo caos** (operador): `POST /operador/caos {"servico": "483"}` tira do replay os ônibus a caminho do ponto da linha onde isso abre um buraco mais cedo, e responde em quantos minutos ele deve aparecer (`buraco_aparece_em_min`). O buraco provocado é marcado (`caos`), fura a fila da triagem e fica fora de `eventos.csv` e `decisoes.csv`. Tudo é desfeito quando o replay recomeça; no máximo 3 casos por volta. `GET /operador/caos` lista os ativos. No caso principal, a 483 deu buraco em 5 min.
- Rotas do operador exigem `Authorization: Bearer <token do Supabase>`. Sem `SUPABASE_URL` e `SUPABASE_ANON_KEY`, respondem 503. Conta sem `app_metadata.papel = "operador"` recebe 403.
- Sem a chave do provedor escolhido (`ANTHROPIC_API_KEY` ou, com `LLM_PROVIDER=gemini`, `GEMINI_API_KEY`), os alertas chegam como "triagem indisponível" com o motivo, e o operador decide sozinho. Ver `app/llm.py` (D-014).
- Validar o detector nos exemplos: `.venv/bin/python -m scripts.validar_detector`.
- **No deploy (operador):** `GET /operador/exportar/eventos.csv`, `GET /operador/exportar/decisoes.csv` e `GET /operador/concordancia` (concordância estrita e na recomendação, por tipo, e quantas vezes a operadora deu razão ao revisor). Sem os eventos do modo caos.
- Gerar `entregas/eventos.csv` e `entregas/decisoes.csv` localmente: `.venv/bin/python -m scripts.exportar_csvs --registro <pasta do registro>`. Com o Supabase configurado, o registro sobrevive ao deploy; sem ele, o disco do Railway é apagado a cada deploy: exporte antes.

## Bora (agente do cidadão)

`POST /bora` (público, exceção em `docs/seguranca-lgpd.md`): `{"mensagem": "quero ir da Praça Seca para a Tiradentes", "historico": [{"papel": "cidadao|bora", "texto": "..."}], "preferencias": {"evitar_linhas": [], "caminhada_max_m": 600, "prioridade": "mais_rapido|menos_caminhada"}, "posicao": {"lat": -22.9, "lng": -43.3}, "modo": "aovivo|replay"}`. Só `mensagem` é obrigatória.

O Claude Haiku 5.5 (`MODELO_BORA`) escolhe entre `buscar_lugar`, `rotas_diretas` (o planejador de `app/previsao/rotas.py`), `rotas_com_baldeacao` (uma troca, `app/previsao/baldeacao.py`), `proximos_onibus` e `avisos_da_linha`, e pergunta de volta quando o lugar é ambíguo. A resposta passa pela autoconferência da triagem (número sem fonte volta para correção; linha que não veio das ferramentas de rota sai). Devolve `{resposta, pergunta_de_volta, opcoes, rotas (com o trecho para o mapa), blocos, passos, modelo, situacao}`. **Blocos** (`app/bora_blocos.py`): o modelo só escolhe o que desenhar (`rota`, `comparacao`, `proximos`, `linha`); os números vêm dos dados. `rota` traz o trajeto, os trechos a pé (estimativa em linha reta a 1,2 m/s) e o passo a passo da viagem (andar, esperar, ônibus, troca). Ferramentas também para endereço (`buscar_endereco`, OpenStreetMap), `pontos_perto_de_mim` e `info_da_linha`. A posição nunca vai para o modelo. Teto global: `BORA_MAX_POR_HORA`.

## Conta do passageiro (opcional)

Login pelo Supabase Auth (qualquer conta; guard `cidadao`). Nada é guardado antes do consentimento explícito. Tabela em `migrations/002_conta_passageiro.sql` (aplicar uma vez, como a 001).

- `POST /conta/consentimento {"aceito": true}` · `GET /conta` · `DELETE /conta` (apaga dados e login)
- `PUT /conta/preferencias` (mesmo formato das preferências do Bora)
- `PUT /conta/rotinas {"rotinas": [{"nome": "Trabalho", "origem": {"stop_id": "...", "nome": "..."}, "destino": {...}, "linha": "371", "dias": ["seg","ter"], "hora": "07:40", "minutos_ate_o_ponto": 5}]}` (até 10; `linha` opcional)
- `GET /conta/agora?modo=replay`: para cada rotina, o primeiro ônibus que dá para pegar no ponto de origem (da linha da rotina ou de qualquer linha direta até o destino), `sair_em_min`, `sair_as` e uma frase para ler em voz alta ("Saia em 4 minutos, às 07:31"). `avisos_por_email` diz se o envio está ligado.
- `POST /conta/rotinas/{i}/teste?modo=`: manda agora, para o e-mail do login, o aviso que a rotina mandaria (até 3 a cada 10 min).

**Problema na rotina e rotas alternativas** (`app/agenda.py`, `analisar`): a rotina tem problema quando o primeiro ônibus que dá para pegar passa 8 min ou mais depois do horário dela, quando nenhum dá para pegar (as duas só são conferidas a partir de 25 min antes, o alcance da previsão), quando o detector achou buraco, atraso, desvio ou viagem que não saiu na linha na última hora, ou quando a operação aprovou um aviso para ela. Aí o planejador busca até 3 rotas sem a linha da rotina (diretas ou com uma troca). `GET /conta/agora` traz `problemas` e `alternativas`, e o aviso por e-mail manda um "Atenção na sua rotina" com as alternativas, uma vez por dia, assim que o problema aparece.

**Aviso por e-mail** (`app/agenda.py`, algoritmo, sem IA): a cada minuto, no ao vivo, para cada rotina com `avisar` num dia marcado e perto da hora planejada (40 min antes a 10 min depois), manda um e-mail quando faltam `avisos_min` minutos para sair de casa (padrão 5 e 3), uma vez por marco por dia. O e-mail é lido do Supabase Auth na hora de enviar e não fica na nossa tabela. Envio pelo Resend (padrão) ou pelo Brevo (`EMAIL_PROVEDOR=brevo`, `BREVO_API_KEY` e `EMAIL_REMETENTE` com o e-mail verificado no Brevo, D-015). Resend: `RESEND_API_KEY` e `EMAIL_REMETENTE` no Railway (sem domínio verificado no Resend, o remetente `onboarding@resend.dev` só entrega para o e-mail dono da conta do Resend).
