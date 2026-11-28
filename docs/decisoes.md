# Registro de decisões

Toda decisão grande fica aqui, da mais nova para a mais antiga. Formato: data, decisão, motivo, quem aprovou.

## D-016 · Trechos a pé desenhados pelas ruas (roteador de pedestres) · 28/11/2026

**Problema:** o mapa da rota desenhava cada trecho a pé (até o ponto, troca e até o destino) como linha reta, que às vezes cortava prédios ou o mar. A distância já vinha pelas ruas (`a_pe.py`), só o desenho era reto.
**Decisão:** `app/previsao/caminhada.py` pede o caminho a pé a um roteador, escolhido por `WALK_ROUTER`: `osrm` (padrão, servidor público do OpenStreetMap, sem chave; `OSRM_FOOT_URL` troca o endereço), `google` (Routes API, modo WALK, só com `GOOGLE_MAPS_API_KEY` no Railway, máscara de campos mínima para custo baixo; sem chave cai no OSRM) ou `reta`. `/previsao/rotas` ganha o campo opcional `caminhos_a_pe` (coords, metros, segundos, fonte, aproximado) nas 3 primeiras rotas. Timeout de 2 s, chamadas em paralelo, cache em memória por par de pontos (~11 m) e no máximo `WALK_ROUTER_MAX_POR_MIN` (60) chamadas por minuto. Se o roteador falhar, sai a reta com `aproximado: true` e o mapa desenha tracejado; caminho real sai em linha cheia. Tempos e ordem das rotas não mudam (continuam do planejador). Testes sempre com `WALK_ROUTER=reta` (`tests/conftest.py`) ou cliente HTTP falso.
**Aprovado por:** pendente (Gabriel, no PR).

## D-015 · E-mail da agenda também pelo Brevo · 28/11/2026

**Problema:** sem domínio próprio, o Resend fica em modo de teste (remetente `onboarding@resend.dev`) e só entrega no e-mail do dono da conta; o endereço do Render não permite DNS, e o SMTP do Gmail é bloqueado pelo Railway fora dos planos pagos.
**Decisão:** `EMAIL_PROVEDOR` escolhe quem envia: `resend` (padrão, nada muda) ou `brevo` (API HTTPS v3, remetente único verificado por e-mail, sem domínio). Variáveis no Railway: `EMAIL_PROVEDOR`, `BREVO_API_KEY`, `EMAIL_REMETENTE` (`Nome <email verificado>`). Mesma função `enviar_email` em `app/agenda.py`, sem dependência nova, timeout de 10 s; 401/403 viram mensagem em português (chave inválida, IP bloqueado ou remetente não verificado), nunca 500, sem a chave e com o e-mail do destinatário mascarado no log.
**Aprovado por:** Gabriel, no projeto, 28/11/2026.

## D-015 · Prefeitura e operador são papéis separados; só a Prefeitura cria operadores · 28/11/2026

**Decisão:** dois papéis no `app_metadata.papel` do Supabase Auth. `prefeitura`: visão geral, relatórios e chat (`/admin/*`, guard `prefeitura`) e cadastro de operadores (`POST /admin/operadores`). `operador`: triagem e modo caos (`/operador/*`, guard `operador`), com motivo obrigatório no caos que chega ao passageiro com o atraso estimado (`app/motivo.py`). Cada área tem o seu login (`/prefeitura/login` e `/operador/login`); uma conta não entra na área da outra (403).
**Como nasce a conta:** a da Prefeitura é marcada uma vez no Supabase (SQL: `update auth.users set raw_app_meta_data = raw_app_meta_data || '{"papel":"prefeitura"}' where email = '...'`). A de operador é criada pela Prefeitura na aba "Operadores": o backend chama a API admin do Supabase com a `SUPABASE_SERVICE_ROLE_KEY` (só no Railway), já confirmada e com `papel = "operador"`. A senha vai só ao Supabase.
**Atraso lançado sem tirar ônibus:** `POST /operador/ocorrencia` (linha + motivo). `app/ocorrencia.py` mede o trânsito de agora nos trechos da linha; a IA (modelo do revisor, por ferramenta com esquema fechado) devolve categoria, minutos a mais e recomendação (`seguir`, `considerar_outra`, `evitar_rota`); em trânsito, o medido é o piso. Sem IA, regras por categoria. O texto ao passageiro é montado no backend com o motivo entre aspas; com `evitar_rota`, o card da rota mostra "Evite esta rota se puder".
**Atraso nos horários e no ao vivo:** o atraso da ocorrência soma na chegada dos ônibus da linha (rotas reordenadas e `/previsao/ponto`). No ao vivo a ocorrência vale 1 h de relógio real (`POST /operador/ocorrencia` com `modo: "aovivo"`), guardada em memória. "Saiu mais tarde" no status: espera pelo próximo maior que 1,5× o intervalo típico da linha (e 5 min a mais).
**Aprovado por:** pedido do Antonio na thread, 28/11/2026 ("só faça"); o Gabriel confirma no merge.

## D-014 · Provedor de IA trocável: Claude ou Gemini · 28/11/2026

**Problema:** o crédito da API da Anthropic acabou no meio do evento; triagem, revisor, Bora e "Pergunte aos dados" ficaram sem IA.
**Decisão:** uma camada fina em `backend/app/llm.py` escolhe o provedor pela variável `LLM_PROVIDER` (`claude`, padrão, ou `gemini`). O cliente tem sempre a forma da API da Anthropic (`messages.create`, blocos `text`/`tool_use`); no Gemini um adaptador REST (`generateContent`, sem dependência nova) traduz ferramentas para `functionDeclarations`, as respostas de volta, guarda o `thoughtSignature` e usa `responseJsonSchema` quando não há ferramenta ativa (com ferramentas, o esquema vai no texto do sistema e a resposta passa pela mesma validação pydantic). Modelos por papel, configuráveis: triagem `gemini-3.6-flash` e revisor `gemini-3.5-flash-lite` (continuam diferentes entre si e do detector por regras, como o Nível 3 exige); Bora e Prefeitura `gemini-3.5-flash-lite`. Com `GOOGLE_CLOUD_PROJECT`, a mesma chave vai para o Vertex AI (modo express); `-preview` que der 404 é tentado sem o sufixo.
**Segurança e custo:** sem chave do provedor escolhido, nada é chamado e a tela diz o motivo ("LLM_PROVIDER=gemini, mas GEMINI_API_KEY não está configurada"); sem crédito (429), chave inválida ou rede fora, o erro vira `ErroLLM` com texto claro e sem a chave, e o fluxo cai no fallback de sempre (operadora decide sem parecer, Bora pede para usar a busca, Prefeitura volta para as palavras-chave). Teto global `LLM_MAX_CHAMADAS_HORA` (padrão 400), timeouts de 15 a 30 s. `GET /` mostra provedor, modelos e se há chave (nunca o valor).
**Aprovado por:** pedido do Gabriel na thread, 28/11/2026.

## D-013 · "Pergunte aos dados" vira um agente com ferramentas de leitura · 28/11/2026

**Decisão:** pergunta livre no chat da /prefeitura é respondida por um agente (Claude Haiku 5.5, loop de tool use da API Anthropic em `backend/app/prefeitura/agente.py`) que pesquisa nos dados com ferramentas somente leitura e escreve a resposta em blocos do esquema da D-009. Sem SQL livre, sem dado pessoal, até 30 linhas por consulta, 6 rodadas, 120 mil tokens e ~38 s por pergunta. Números recontados no registro cru antes do selo "verificado". As 6 perguntas prontas seguem como atalho; sem chave ou com falha, volta o roteador antigo.
**Motivo:** o Gabriel pediu um chat real que pesquisa nos dados do banco, não só um escolhedor de análise pronta. Haiku 5.5 pelo custo e pela latência (a tela espera até 60 s); dá para trocar por `MODELO_PREFEITURA_AGENTE`.
**Aprovado por:** pedido do Gabriel na thread, 28/11/2026.

## D-012 · Publicamos o nosso feed GTFS-realtime (Trip Updates) · 28/11/2026

**Decisão:** `GET /previsao/gtfs-rt/trip-updates` publica as nossas previsões no padrão GTFS-realtime (Trip Updates, protobuf). Cada ônibus com posição vira um TripUpdate com `route_id` do GTFS estático, o veículo e a chegada prevista (`arrival.time`) nos próximos 12 pontos. `?formato=json` mostra o mesmo conteúdo legível. O feed é refeito no máximo a cada 30 s (cache em memória) e usa o mesmo cálculo da tela (`Previsor.preve`). No replay o horário do feed é o simulado (o JSON diz `simulado: true`).
**Motivo:** bônus do desafio (feed GTFS-realtime) e a Prefeitura não publica `trip-updates` (404): com isso, apps como Moovit e Google Maps poderiam ler a nossa previsão. Só leitura e sem dado pessoal (veículo, linha, ponto e horário).
**Limite conhecido:** sem `trip_id`, porque o GPS quase nunca traz um que bata com o GTFS; a viagem é identificada por `route_id` + veículo. Montar o feed da rede inteira leva ~2,5 s com o trânsito já calculado.
**Aprovado por:** proposto na thread do ao vivo (28/11/2026); o Gabriel confirma no merge.

## D-011 · Frontend também como site estático no Render · 28/11/2026

**Problema:** a Vercel bloqueou deploys por 24 h (limite de 100 por dia no plano grátis); o site publicado parou antes do Bora, da conta e do planejador novo.
**Decisão:** exportar o Next.js como site estático (`output: "export"`) e publicar `frontend/out/` no Render (Static Site, não dorme). **Atualização (Gabriel, 28/11):** o Render é o frontend oficial (https://builders-day.onrender.com); a Vercel ficou só de reserva. Passos em [deploy-render.md](deploy-render.md).
**Consequência:** sem rotas de servidor no Next (API routes, middleware, Server Actions); tudo de servidor fica no backend. Saíram `cacheComponents` e `partialPrefetching`, que não funcionam com export. Vercel também aceita o export, então o deploy manual da D-008 segue valendo.
**Aprovado por:** Gabriel, 28/11/2026.

## D-010 · Modo ao vivo pelo GTFS-Realtime da SMTR · 28/11/2026

**Decisão:** o modo ao vivo lê o feed GTFS-Realtime `vehicle-positions` (https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions) no lugar da API JSON antiga (`its.mobilidade.rio`), que caiu. Uma consulta a cada 30 s, nunca mais rápido, e a última foto fica salva em `DATA_DIR/aovivo/`. O protobuf é lido por um decodificador pequeno em `backend/app/previsao/gtfsrt.py` (sem dependência nova). A linha sai do `route_id` pelo `routes.txt` do GTFS do desafio (`backend/modelo/linhas-por-route-id.json`), completado pelo GTFS estático atual da SMTR (baixado uma vez no início, guardado por 1 dia). O traçado sai do `trip_id` quando o modelo conhece aquele `shape_id`; senão é deduzido pela posição, como já fazíamos (`infere_shape`). A API antiga continua como alternativa com `FONTE_AOVIVO=its`.
**Motivo:** a organização avisou em 28/11 às 14h56 que o GTFS-Realtime está no ar (cerca de 1.364 ônibus, posições com ~38 s) e que o JSON antigo de ônibus e a API centralizada estão fora. O limite é de 5 req/s por IP, dividido entre todos os times, e o pedido é consultar no máximo a cada 30 s e guardar os dados. O bônus do desafio é outra coisa (publicar o nosso próprio feed GTFS-realtime) e não é coberto por esta decisão.
**Como cai para o replay:** se o feed falhar, `/` mostra `veiculos: 0` e o erro, e a tela abre no replay com o aviso (mesmo caminho de antes, D-005). O feed não tem `trip-updates`: a previsão de chegada continua sendo a nossa.
**Aprovado por:** pedido do Gabriel na thread, 28/11/2026.

## D-009 · Área da Prefeitura com chat em blocos verificados · 28/11/2026

**Decisão:** `/admin/*` reaproveita o login e o papel do operador (o guard `exigir_admin` é o mesmo `operador`). O chat "Pergunte aos dados" responde com blocos de schema fechado (texto, numero, grafico, tabela, mapa, fontes, acao) montados por análises em Python. O Claude só escolhe qual análise responde; os números vêm do registro e são recalculados antes de ganhar o selo "verificado". Detalhes em [prefeitura.md](prefeitura.md).
**Motivo:** número inventado por IA num painel da Prefeitura é o pior erro possível; com a IA só no roteamento, ele não acontece. Sem dependência nova.
**Pedido por:** Antonio, 28/11/2026.

## D-008 · Deploy manual do frontend com `vercel --prod` · 28/11/2026 · substituída pela D-011

**Substituída:** às 15h40 a Vercel recusou também o `vercel --prod`. O frontend oficial passou a ser o Render (D-011).


**Problema:** às 14h45 a Vercel passou a recusar o deploy automático de cada commit na `main` ("Deployment rate limited — retry in 24 hours"). O plano gratuito aceita 100 deploys por dia, e os previews de cada PR gastaram a cota. O site ficou parado no #54 enquanto a `main` seguia (#57 a #60).
**Decisão:** enquanto durar o bloqueio, quem faz o merge de algo que mude `frontend/` publica na mão com `vercel --prod --yes` na raiz do repositório, de uma cópia limpa da `main`, e confere o site. Passo a passo em [gitflow.md](gitflow.md#deploy-manual-do-frontend-na-vercel). Testado às 15h01: o deploy pelo CLI passou e o site foi para o #60.
**Alternativas:** mudar para o Render (refazer o deploy do zero perto do prazo, descartado) ou o plano Pro da Vercel (custa, fica como plano B).
**Aprovado por:** Gabriel, 28/11/2026.

## D-007 · Planejador de rotas por rodadas, com espera pela frequência · 28/11/2026

**Problema:** `GET /previsao/rotas` só montava uma rota se já houvesse, agora, um ônibus visível chegando a cada ponto de embarque. Em viagem longa (Barra → Zona Sul, ~1 h) o ônibus da segunda perna muitas vezes ainda nem saiu, e a rota sumia. Barra Shopping → Flamengo voltava vazio.
**Decisão:** `backend/app/previsao/planejador.py`, busca por rodadas no estilo RAPTOR sobre os traçados do GTFS (rodada k = k ônibus). Embarque no ponto onde a pessoa chega mais cedo + metade do intervalo da linha; viagem pelo tempo típico do trecho (o mesmo do Nível 1); baldeação a pé até 300 m entre pontos (antes 150 m). Intervalo = duração da volta ÷ ônibus da linha no ar, medido no GPS de agora (4 a 40 min); linha com um ônibus só não entra por estimativa. Depois de achar o caminho, cada perna é refeita com a previsão do Nível 1 do ônibus real que chega a tempo; sem ônibus visível, a perna vem com `estimado: true` e `intervalo_min`. Alternativas: a busca roda de novo proibindo a linha mais longa da melhor rota. Ranking: porta a porta + 5 min por troca. Cada rota traz `explicacao` em texto simples.
**Formato:** compatível. Só campos novos opcionais (`estimado`, `intervalo_min`, `explicacao`); `id_veiculo` vem vazio na perna estimada. `planejar` e `planejar_com_troca` (usadas pelo Bora) passam a usar o mesmo planejador.
**Limites:** até 1 troca na API, porque a tela e o mapa desenham duas pernas (o algoritmo aceita `max_trocas=2`). Só ônibus municipal: o GTFS da SMTR (`gtfs_schedule.zip`) não traz BRT, metrô, trem nem VLT, então não sugerimos nenhum deles.
**Medido** (replay de 03/01, 6 pares Zona Oeste/Barra → Zona Sul/Centro, às 13:15, 13:30, 13:45 e 14:00 UTC; 24 consultas):

| | Antes | Depois |
| --- | --- | --- |
| Consultas sem nenhuma rota | 6 de 24 | 0 de 24 |
| Barra Shopping → Flamengo | rota em 3 de 4 horários, 1 ou 2 opções | 4 de 4, 8 opções (melhor 51 a 68 min) |
| Taquara → Botafogo | 2 de 4, melhor 95 a 109 min | 4 de 4, melhor 81 a 87 min |
| Tempo de resposta | até 0,3 s | até 0,8 s |

**Aprovado por:** pedido do Gabriel (planejador mais assertivo), 28/11/2026; formato da API mantido.

## D-006 · Agenda do passageiro com aviso por e-mail (Resend) · 28/11/2026

**Decisão:** a agenda (extra 2.2) avisa por **e-mail**, enviado pelo backend com o Resend (`RESEND_API_KEY` e `EMAIL_REMETENTE` no Railway). O cálculo de quando sair é um algoritmo em Python (`app/agenda.py`): previsão do Nível 1 no ponto de origem, menos a caminhada até o ponto e 1 min de folga. Sem IA. Os avisos rodam só no ao vivo (horário real).
**Motivo:** e-mail sobe hoje com uma chave e uma chamada HTTP, sem dependência nova. O WhatsApp oficial exige aprovação de modelo de mensagem pela Meta (dias); sem ela, só o sandbox, para números cadastrados à mão.
**Descartado:** WhatsApp (prazo); notificação do navegador (Web Push: dependência nova e não funciona com o navegador fechado em todo celular).
**Pedido por:** Antonio, 28/11/2026. **Aguarda o ok do Gabriel** (serviço externo novo).

## D-005 · Modo ao vivo com o GPS da SMTR, replay como alternativa · 28/11/2026

**Decisão:** o backend sobe dois modos com o mesmo modelo treinado nos sábados do histórico. `aovivo` busca cada minuto fechado da API de GPS da SMTR (`its.mobilidade.rio/v1/geolocalizacao/veiculos`, só ônibus, páginas de 5.000, 4 req/s) e guarda os últimos ~40 min. `replay` continua como estava. O padrão vem de `MODO` (padrão `aovivo`) e cada rota de previsão aceita `?modo=`. A tela mostra sempre o modo ativo e o horário (real ou simulado), e tem um seletor para trocar.
**Limpeza:** a mesma do replay (`modelo.registro`: sem posição, relógio fora de −10/+2 min do minuto de recebimento). Diferença do dado ao vivo: ~40% da frota (fornecedor Zirix) vem sem `shape_id`; deduzimos o traçado pela linha e pelo sentido em que o ônibus anda sobre ele (`aovivo.infere_shape`). Ônibus parado sem histórico fica sem previsão até andar. Traçados mais novos que o nosso GTFS (~3% dos registros) ficam sem previsão.
**Formato:** `GET /` passou a devolver `{ok, modo, modos: {aovivo: {horario, ultimo_minuto, veiculos, erro}, replay: {horario, simulado}}}`. Nenhum dado ao vivo vai para as entregas nem para os casos do desafio.
**Pedido por:** Gabriel, 28/11/2026.

## D-004 · Modelo de previsão versionado, sem treino no deploy · 28/11/2026

**Decisão:** o modelo pronto (`backend/modelo/modelo-previsao.pkl`, ~12 MB) vai para o Git. O build do Railway só baixa o GPS do replay e não treina mais.
**Motivo:** treinar a cada deploy custava ~2 a 4 min, e o modelo só muda quando muda o código do treino ou o histórico. Isso não acontece entre deploys.
**Exceção à regra de não versionar arquivo grande:** vale só para esse arquivo. Quem mudar o treino roda `scripts/baixar_dados.py --treino` e `scripts/treinar_previsao.py`, e commita o `.pkl` novo no mesmo PR. Dados brutos continuam fora do Git, em `data/`.
**Aprovado por:** Gabriel, 28/11/2026.

## D-003 · Previsão de chegada (Nível 1) · 28/11/2026

**Abordagem:** mesma régua do gabarito (`backend/app/previsao/modelo.py`; geometria copiada de `scripts/chegadas_observadas.py` oficial).
1. **Posição:** projeção do último GPS disponível no traçado (`shape_id`), em metros.
2. **Tempo típico:** mediana do tempo de cada trecho ponto → ponto seguinte daquele traçado, nas chegadas observadas dos sábados do histórico. Trecho sem histórico usa a velocidade mediana do traçado (ou 18 km/h).
3. **Trânsito de agora:** com o GPS disponível dos últimos 30 min, calculamos as passagens de todos os veículos (mesmo algoritmo do gabarito) e o fator tempo recente ÷ típico de cada trecho (par de pontos, de qualquer linha). O fator é puxado para 1 quando há poucas passagens e fica entre 0,5 e 2,5. Na API, é recalculado a cada 5 min de dado.
4. **Correção por estado:** o veículo é `terminal` (menos de 200 m do início do traçado), `parado` (menos de 0,5 m/s nos últimos 3 min) ou `andando`. Para cada estado e minuto previsto, aplicamos o deslocamento que põe mais erros dentro de ±2 min. Esse deslocamento é aprendido em cada dia do histórico com um modelo treinado só nos outros dias. Ele corrige a espera no terminal e o mesmo corte de 20 min que o avaliador usa.

**Validação** (treinado só com 07 e 14/11; o dia 21 e os exemplos, que são recortes dele, ficam de fora):

| Conjunto | Versão 1 (1 e 2) | Versão 2 (1 a 4) | Baseline oficial |
| --- | --- | --- | --- |
| Rede inteira 21/11, pedidos montados às 13:40Z e 14:10Z (21.376 com resposta) | 77,0% | **80,3%** | 40,9% |
| Exemplo 629 | 81,8% | 83,3% | 45,2% |
| Exemplo 557 | 77,5% | 80,4% | 38,3% |
| Exemplo 483 | 66,1% | 66,9% | 26,1% |
| Exemplo 867 | 89,3% | 91,7% | 46,9% |
| Exemplo 863 | 71,1% | 74,6% | 42,6% |

Por horizonte (21/11, versão 2): até 5 min 97,2%, de 5 a 10 min 81,1%, de 10 a 20 min 63,0%. Meta da Prefeitura: 90%.
**Testado e descartado** (pioraram em 21/11): média e média aparada no lugar da mediana; usar só trechos depois das 13h30 UTC; corrigir pelo ritmo recente do próprio veículo; multiplicar o tempo típico por 1,05 ou 1,1; correção pela mediana do erro (a distribuição no terminal tem dois picos); janela de trânsito de 15 ou 60 min.
**Entregas:** `entregas/previsoes-caso-principal.csv` (42.480 pedidos) e `entregas/previsoes-caso-adicional.csv` (226), todos respondidos, gerados com o modelo dos três sábados.
**Deploy:** o build do Railway baixa os dados oficiais (commit fixo, SHA-256 conferido) e treina lá; nada de `data/` no Git.
**Aprovado por:** Gabriel, 28/11/2026 (formato dos endpoints `GET /previsao` e `GET /previsao/ponto`, e deploy treinando no build).

## D-002 · Bibliotecas do frontend · 28/11/2026

**Decisão:** Tailwind CSS (v4) para estilo, `lucide-react` para ícones de interface, `axios` para chamar a API, sempre por um cliente central em `frontend/lib/api.ts`, e `@supabase/supabase-js` para o login do operador (só a chave pública no navegador).
**Motivo:** escolha do Gabriel. Tailwind é rápido para o time montar telas responsivas; as cores da identidade viram classes pelo `@theme` (ver [frontend/identidade-visual.md](frontend/identidade-visual.md)). Os ícones de evento e a marca continuam os desenhados em `frontend/identidade/`.
**Aprovado por:** Gabriel, 28/11/2026.

## D-001 · Stack e hospedagem · 28/11/2026

**Decisão:**

| Peça | Escolha | Onde roda |
| --- | --- | --- |
| Frontend | Next.js (TypeScript) | Vercel |
| Backend | Python 3.12 + FastAPI | Railway |
| Banco | Postgres gerenciado | Supabase |
| Detector de eventos | Regras em Python (sem IA) | Backend |
| Triagem | Claude (Anthropic), modelo diferente do detector | Backend |

**Motivo:** o problema é quase todo dado e ML, e os scripts oficiais e o avaliador são Python. Next.js o Gabriel já conhece. Vercel, Railway e Supabase sobem em minutos e o Claude opera tudo por CLI, o que cabe no prazo de hoje.
**Descartado:** NestJS (exigiria Python à parte para o ML, três peças em vez de duas); AWS hoje (mais tempo de configuração e mais pontos para errar a segurança; migrar depois é levar um container e um Postgres); Render grátis (dorme e demora ~50 s para acordar).
**Risco conhecido:** memória do backend no replay da rede inteira. Mitigação: pré-processar os dados por linha.
**Aprovado por:** Gabriel, 28/11/2026.

## D-000 · Divisão frontend/backend · 28/11/2026

**Decisão:** o projeto tem `frontend/` e `backend/` separados. O frontend só fala com o backend pela API.
**Motivo:** pedido do Gabriel; mantém chaves e dados longe do navegador.
**Aprovado por:** Gabriel.
