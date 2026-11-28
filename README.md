# No Ponto

**Time:** Mente Boa · **Integrantes:** Gabriel Pereira (@gaabrielpereiraa), Júlia Carneiro (@juuj-carneiro), Antonio Lenz Cesar (@antoniolenzcesar)
**Trilha:** Prefeitura do Rio · Desafio "Monitor Inteligente da Mobilidade"

**Deploy:** https://builders-day.onrender.com · **API:** https://builders-day-production.up.railway.app

---

## O problema

Duas pessoas sofrem com o ônibus do Rio todos os dias, e nenhuma tem a informação na hora:

- **A operadora do Centro de Controle Operacional (CCO) da SMTR.** A Prefeitura tem o planejado (GTFS) e o realizado (GPS de ~4 mil ônibus a cada ~10 s), mas não cruza os dois em tempo real. Atraso, ônibus que some e desvio só são apurados no dia seguinte (D+1) ou horas depois. A falha vira informação quando o passageiro já esperou.
- **O passageiro, cerca de 3 milhões por dia.** Em 485 das 494 linhas o GTFS só diz "passa a cada X minutos". Ele espera sem saber, e ninguém avisa quando a linha está com problema. Para quem é cego ou tem baixa visão, não há nem o letreiro.

**Custo:** minutos de espera sem informação para quem está no ponto, e uma operação que reage depois do fato. (Não temos dado de demanda, então não multiplicamos por passageiros.)

## A solução, em uma frase

O No Ponto prevê quando cada ônibus chega, detecta o que saiu do planejado, usa agentes de IA para investigar cada alerta e propor o aviso, e **uma pessoa da operação decide** o que chega ao passageiro, que também pode perguntar ao **Bora**, um agente que acha a linha e responde em voz alta.

## Como testar (para o jurado)

> **Use o modo Replay** (botão no topo da tela). Ele roda sobre os dados oficiais do desafio com **horário simulado visível**. O modo Ao vivo usa o GTFS-Realtime da SMTR (posições dos ônibus, atualizadas a cada 30 s); se o feed cair, a tela abre no Replay com aviso.

**1. Passageiro (sem login), cerca de 1 minuto**
1. Abra https://builders-day.onrender.com e toque em **Replay**.
2. Toque em **"Já sei a minha linha"**, digite **483**, escolha o sentido e um ponto (ex.: Estação Penha) e toque em **Buscar ônibus**. Ou diga onde você está e para onde vai (por endereço ou "Usar minha localização").
3. Veja os próximos ônibus com o tempo de chegada e aperte **Ouvir**: a previsão é lida em voz alta.

**2. Operadora do CCO (login de demonstração enviado aos jurados em canal privado), cerca de 7 minutos**
1. Entre em **Operador**. A fila mostra os alertas que o detector encontrou e que os agentes já investigaram.
2. **Modo caos:** peça "remover ônibus" na linha **483**. A resposta diz em quantos minutos o buraco deve aparecer (cerca de 5 min de horário simulado).
3. Quando o alerta "provocado pelo modo caos" chegar, abra-o e veja:
   - a evidência do detector;
   - **"O que o agente investigou"**: as ferramentas que a IA escolheu chamar e o que cada uma devolveu;
   - a recomendação (avisar ou não, texto sugerido, confiança) e o parecer do **revisor**, outro modelo que tenta derrubá-la.
4. **Aceite, ajuste ou rejeite.** A decisão fica registrada com o seu nome e o horário.
5. Se aceitou, o aviso aparece para o passageiro daquela linha (tela do passageiro e `GET /avisos?servico=483`).

**3. Bora (sem login)**: "quero ir da Praça Seca para a Saens Peña". O agente procura os pontos, pergunta quando o lugar é ambíguo, acha a linha direta ou com uma troca, e responde com o tempo do ônibus de agora.

## Arquitetura e agentes

```
GPS (replay dos dados oficiais, ou API ao vivo da SMTR)
   │
   ▼
Nível 1 · Previsão (código, sem IA): posição no traçado + tempo típico por trecho + trânsito de agora
   │
   ▼
Nível 2 · Detector (REGRAS, sem IA): comboio, buraco, desvio, atraso → evento candidato com evidência e confiança
   │  só eventos com confiança ≥ 0,6 seguem (custo)
   ▼
Nível 3 · Agente de triagem (Claude Sonnet 5.5): escolhe entre 6 ferramentas sobre os dados do instante,
   │      recomenda avisar ou não, com texto falável e confiança
   ├─ Autoconferência (código): todo número do texto precisa vir de uma ferramenta; senão volta ao agente
   ├─ Revisor (Claude Haiku 5.5, OUTRO modelo): tenta derrubar a recomendação com as mesmas ferramentas
   ▼
Operadora (humana): aceita, ajusta ou rejeita. Decisão registrada (nome + horário) e exportada para decisoes.csv
   │  confiança baixa, texto reprovado ou revisor contra → "precisa de olho humano", no topo da fila
   ▼
Passageiro: só vê aviso que uma pessoa aprovou (tela, voz, GET /avisos)

Bora (Claude Haiku 5.5): agente do cidadão com ferramentas de busca de ponto, rotas e previsão; pergunta de volta;
mesma autoconferência (linha ou número sem fonte não sai)
```

**Por que é agêntico e não "IA que escreve texto":**

- **Os agentes decidem os passos.** A triagem escolhe quais ferramentas chamar em cada alerta (até 6), e o caminho muda de um caso para outro. Os passos ficam gravados e aparecem na tela.
- **Usam ferramentas de verdade** sobre os dados do instante: passagens no ponto, previsão do Nível 1, vizinhos da linha, qualidade do GPS e decisões anteriores da operadora. O agente nunca lê o GPS bruto (1,8 milhão de registros): o código calcula, e o agente investiga o JSON de um alerta.
- **Conferem o próprio resultado:** a autoconferência em código e um revisor com outro modelo.
- **Sabem quando chamar o humano:** confiança baixa, revisor contra ou texto reprovado põem o alerta no topo da fila.
- **Aprendem com a operadora:** as decisões humanas parecidas (sem o nome do operador) voltam como exemplo para o agente.

**"Modelo diferente" (exigência do desafio):** o detector é por **regras** (`regra-buraco-v1`, `regra-comboio-v1`, `regra-desvio-v1`, `regra-atraso-v1`). A triagem é o **Claude Sonnet 5.5**, e o revisor é o **Claude Haiku 5.5**. O modelo que respondeu fica gravado em cada triagem e em cada linha de `decisoes.csv`.

**Regra do instante (nada do futuro):** um registro de GPS só vale em T se `datetime < T` e `minuto_utc < T`. Isso vale na previsão, nas passagens do detector (`backend/app/eventos/passagens.py`) e nas ferramentas dos agentes. Um teste garante que nenhuma evidência de evento é posterior ao horário em que ele foi detectado.

**Stack:** Next.js (site estático no Render) · FastAPI em Python (Railway) · Supabase (login do operador e registro, com RLS) · Claude (Anthropic). Decisões em [`docs/decisoes.md`](docs/decisoes.md).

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

**Triagem (Nível 3)**: concordância entre IA e operadora em `<N>` decisões: `<X>%` (meta da Prefeitura: 85%). `<preencher depois da sessão de decisões>`

## Entregas

| Arquivo | Conteúdo |
| --- | --- |
| [`entregas/previsoes-caso-principal.csv`](entregas/previsoes-caso-principal.csv) | 42.480 pedidos, todos respondidos |
| [`entregas/previsoes-caso-adicional.csv`](entregas/previsoes-caso-adicional.csv) | 226 pedidos, todos respondidos |
| `entregas/eventos.csv` | Eventos do detector no replay, colunas oficiais (baixados de `GET /operador/exportar/eventos.csv`) |
| `entregas/decisoes.csv` | Decisões humanas sobre os alertas triados, colunas oficiais (`GET /operador/exportar/decisoes.csv`; concordância em `GET /operador/concordancia`) |

Os eventos provocados pelo modo caos são demonstração e ficam fora dos CSVs.

## O que veio pronto

- **Dados:** GPS, GTFS, exemplos, casos e scripts oficiais do desafio (SMTR, Prefeitura do Rio de Janeiro). A geometria de `scripts/chegadas_observadas.py` foi copiada para `backend/app/previsao/modelo.py`, para usar a mesma régua do gabarito.
- **Ao vivo:** GTFS-Realtime `vehicle-positions` da SMTR (`dados.mobilidade.rio`), consultado a cada 30 s (D-010).
- **Nosso feed GTFS-realtime (bônus):** `GET /previsao/gtfs-rt/trip-updates` publica as nossas previsões como Trip Updates (protobuf; `?formato=json` para ler). Ver D-012.
- **Bibliotecas:** FastAPI, Uvicorn, NumPy, Pydantic, SDK `anthropic` · Next.js, React, Tailwind, axios, lucide-react, Leaflet e react-leaflet, `@supabase/supabase-js`.
- **Serviços:** Supabase (Auth e Postgres), mapa base da CARTO e busca de endereço no OpenStreetMap (Nominatim).
- **Modelos:** Claude Sonnet 5.5 e Claude Haiku 5.5 (Anthropic).

## Como a IA foi usada para construir

Cada integrante trabalhou com o seu Claude Code. As regras do projeto ([`CLAUDE.md`](CLAUDE.md) e [`docs/`](docs/)) funcionam como memória compartilhada: gitflow com um PR por tarefa, quadro de quem faz o quê ([`docs/quadro.md`](docs/quadro.md)), decisões registradas e um hook que, a cada `git pull`, mostra ao Claude de cada pessoa as regras que mudaram. Os PRs do backend trazem testes (`backend/tests`, rodados com `python -m pytest -q tests`) e a validação contra os dados oficiais (`backend/scripts/validar_detector.py`, D-003).

## Limitações (honestas) e próximos passos

- A previsão está em 80% com erro de até 2 min (meta: 90%). Ela erra mais nos horizontes de 10 a 20 min e com o ônibus parado no terminal.
- O detector e os agentes rodam sobre o **replay**. O modo ao vivo serve à previsão e depende da API da SMTR estar no ar.
- Eventos são **candidatos**: não há confirmação oficial da SMTR. "Viagem que não saiu" ainda não é detectada, porque exige carregar os horários planejados do GTFS.
- Rotas com no máximo uma troca. O Bora só responde sobre o "agora".
- **Próximos passos:** detector e agentes no ao vivo, viagem que não saiu, Service Alerts no nosso feed GTFS-realtime para Moovit e Google Maps, aviso ativo por WhatsApp a quem usa a linha, e o mesmo motor para BRT, VLT e vans.
