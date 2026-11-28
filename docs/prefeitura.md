# Área da Prefeitura (/prefeitura)

Painel para a gestão da Prefeitura: o que aconteceu na operação dos ônibus, o que a IA e as pessoas decidiram, e um chat que responde com os dados. Tudo é **somente leitura** e **sem dado pessoal de passageiro**.

## Acesso

- Todo endpoint `/admin/*` usa o guard `exigir_admin` (`backend/app/routes/admin.py`). Ele usa o guard `app.guards.prefeitura`: login no Supabase Auth e `app_metadata.papel = "prefeitura"`, **papel separado do operador**. Sem token: 401. Conta sem o papel (inclusive a de operador): 403.
- Toda resposta traz `modo` e `horario_dos_dados`. Hoje é sempre `replay`, porque o detector e a triagem rodam só no replay (D-005), com horário simulado.

## Tela (`frontend/app/prefeitura/`)

Uma página com oito abas: Pergunte aos dados (abre primeiro), Visão geral, Ocorrências, Incidentes, Recomendações, Auditoria, Saúde dos dados e Boletim. Sem sessão, ela pede o login de operador (`/operador/login`). No topo ficam o horário simulado do replay e o modo. `BlocosAdmin.tsx` tem um renderizador por tipo de bloco; o gráfico é SVG próprio, com texto alternativo; o mapa usa o Leaflet e o fundo do `app/mapa.tsx`. "Ver demo guiada" roda as 6 perguntas em sequência e pode ser parada. Links de ação abrem a fila do operador ou a aba Ocorrências já filtrada (`?aba=ocorrencias&linha=371`).

## Endpoints

| Rota | O que devolve |
| --- | --- |
| `GET /admin/kpis` | precisão da previsão dentro de 2 min, ocorrências do dia, linhas afetadas, concordância IA x humano, ocorrências por hora e por tipo, pontos para o mapa |
| `GET /admin/ocorrencias?linha=&tipo=&gravidade=&ultimas_horas=` | lista filtrável; cada ocorrência traz a decisão da IA, do revisor e do humano |
| `GET /admin/incidentes` | ocorrências agrupadas por causa provável e região (grade de ~3 km, com o nome do ponto mais citado) |
| `GET /admin/recomendacoes` | reforço, conferir desvio e aviso pendente, com justificativa e os ids das ocorrências como fonte |
| `GET /admin/auditoria` | trilha das decisões humanas e de cada resposta do chat |
| `GET /admin/saude` | frescor do GPS ao vivo, registros duplicados e descartados, linhas sem `shape_id`, falhas da API nas últimas 24 h, modo atual |
| `GET /admin/boletim?formato=json\|txt` | texto do dia montado com os números do registro; `txt` baixa o arquivo |
| `GET /admin/chat/perguntas`, `POST /admin/chat` | "Pergunte aos dados" |

## Como os números são calculados

- **Ocorrências:** os eventos do detector no registro, um por ocorrência (mesmo critério do `eventos.csv`), sem os do modo caos e sem o que ainda está no futuro do replay.
- **Gravidade:** alta para buraco ou viagem que não saiu com confiança de pelo menos 0,6, ou qualquer evento com confiança de pelo menos 0,85; média a partir de 0,6; baixa abaixo disso.
- **Precisão da previsão:** para até 120 passagens reais de ônibus nos pontos na última hora do replay, pedimos ao modelo a previsão que ele daria 10 min antes e medimos a diferença. Fica em cache por 2 min de replay.
- **Reforço:** pontuação = 2 por buraco de intervalo + 1 por atraso + 0,5 por comboio. É sugestão a partir de um único sábado.

## Chat "Pergunte aos dados" (`backend/app/prefeitura/chat.py`)

1. **Pergunta livre = agente de verdade** (`backend/app/prefeitura/agente.py`, D-013). A IA do provedor configurado (D-014; a tela mostra o nome do modelo que respondeu, campo `modelo_ia`; `MODELO_PREFEITURA_AGENTE`, padrão `claude-haiku-5-5`, esforço baixo) recebe a pergunta e um cardápio de ferramentas **somente leitura**, decide quais chamar e com quais filtros, lê os resultados e pode consultar de novo. Termina chamando `responder` com os blocos. Limites por pergunta: 6 rodadas, 120 mil tokens, ~38 s; passou disso ou a API falhou, cai no plano B (abaixo). Sem SQL livre: cada ferramenta é uma função Python com filtros fechados (linha, tipo, gravidade, janela em minutos, recomendação da IA, decisão humana) e no máximo 30 linhas. Nome de operador não sai em nenhuma ferramenta. Quando os dados não bastam (outros dias, clima, lotação), o agente diz isso.
   - **Atalho:** as 6 perguntas prontas continuam indo direto para as análises fixas (rápidas para a demo).
   - **Plano B:** sem `ANTHROPIC_API_KEY` ou se o agente falhar, o Claude só escolhe uma das 6 análises (`MODELO_PREFEITURA`) e, sem ele, um roteador por palavras.
2. **Zona do Rio:** cada ocorrência ganha `zona` (Centro, Zona Sul, Zona Norte, Zona Oeste, Ilha do Governador ou sem local), calculada pela posição do ponto com faixas de coordenadas aproximadas (`zona()` em `agente.py`, sem serviço externo). As ferramentas filtram por `zona` e `agregar` agrupa por `zona`. Horários que vão para o modelo estão sempre em hora do Rio.
3. **Ferramentas somente leitura:** `indicadores`, `consultar_eventos`, `consultar_decisoes`, `consultar_previsoes`, `agregar`, `comparar_periodos`. Cada resultado traz `fatos` com nome (ex.: `c2.total`). Cada resposta lista as consultas **que de fato rodaram**, com os parâmetros ("Como cheguei nisso"); `roteamento` diz quem respondeu (`agente`, `pronta`, `modelo` ou `palavras`).
3. **Blocos com schema fechado** (`backend/app/prefeitura/blocos.py`): `texto`, `numero`, `grafico`, `tabela`, `mapa`, `fontes`, `acao`. Os blocos do agente passam pelo mesmo esquema; inválido volta para ele como erro e ele corrige. No `mapa` o agente só manda filtros: as coordenadas são preenchidas pelo backend. A ação só pode ser `abrir_fila`, `abrir_ocorrencias` ou `exportar_boletim`, nunca uma URL. Gráfico e mapa têm texto alternativo obrigatório.
4. **Verificação:** cada bloco `numero` é recalculado por um caminho independente, contando direto no registro. Se bater, ganha `verificado`; se não bater, a resposta sai com `verificado: false` e a tela avisa. No agente, o `numero` tem de citar um fato pelo nome, e o fato é recontado no registro cru (sem passar pelas ferramentas); números da conclusão, de textos, tabelas e gráficos têm de aparecer nos resultados das consultas. O que não bateu aparece num bloco "Conferência automática".
5. **Auditoria:** cada resposta é gravada em `DATA_DIR/registro/chat.jsonl` (pergunta, conclusão, consultas, quem perguntou e, no agente, passos, tokens, segundos e modelo). Fica em arquivo e se perde num novo deploy do Railway.

As seis perguntas da vitrine e o que cada uma responde:

| Pergunta | Blocos |
| --- | --- |
| Quais linhas mais atrasaram hoje e em qual trecho? | número, barras, mapa, tabela |
| Compare hoje com os 3 últimos sábados. | o servidor só tem o sábado do replay: a série dos sábados fica **vazia e explicada**; compara a última hora com a anterior (variação em %) |
| Onde a previsão errou mais e por quê? | número, tabela por linha, texto com o método |
| Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu? | números, tabela com IA, revisor e humano, botão para a fila |
| Gere o boletim do dia para a imprensa. | números, texto do boletim, exportar |
| Que linhas deveriam ganhar reforço amanhã? | barras, ranking, recomendação, fontes |

## Limitações conhecidas

- Um sábado só: não há histórico de outros dias no servidor.
- A auditoria do chat fica em arquivo, não no Supabase.
- Os números de duplicados e de linhas sem `shape_id` são do último minuto recebido do ao vivo.
