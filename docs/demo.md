# Roteiro da demo (3 minutos)

Roteiro para apresentar o No Ponto a jurados que nunca viram o projeto. Cada etapa tem **o que dizer** (fala curta), **o que clicar** e um **plano B**. Os tempos somam 3 minutos. A ordem segue a rubrica: impacto (passageiro), fluxo agêntico (operador), produto para a gestão (Prefeitura) e números honestos no fim.

Tudo aqui é o que o código faz hoje. O que ainda não existe está em [Limites que não podemos esconder](#limites-que-não-podemos-esconder).

## Logins (sem senha neste arquivo)

| Onde | Precisa de login? | Onde obter |
| --- | --- | --- |
| Passageiro (https://builders-day.onrender.com) | Não | |
| `/operador` | Sim, conta de operador (Supabase Auth com `app_metadata.papel = "operador"`) | Peça ao Gabriel a conta de demonstração. Ela vai aos jurados em canal privado.
| `/prefeitura` | Sim, conta **da Prefeitura**, outra (`app_metadata.papel = "prefeitura"`) | Peça ao Gabriel. Vai aos jurados junto com a de operador, em canal privado. Nunca escreva a senha no repositório, no slide ou no chat do evento. |

## Checklist antes de subir no palco (comece 10 min antes)

1. **Backend pronto.** Abra https://builders-day-production.up.railway.app/ e confira que responde. Se houve deploy do backend nos últimos 3 minutos, o replay ainda está carregando: espere. **Não faça merge de backend na hora da demo**, porque cada deploy reinicia o replay e apaga o modo caos.
2. **IA ligada.** Na mesma resposta de `GET /`, `ia.disponivel` deve ser `true` e `ia.provedor` deve ser `gemini`. Se estiver `false`, os alertas chegam como "triagem indisponível" (veja o plano B da etapa 2).
3. **Ao vivo com ônibus.** Ainda em `GET /`, `modos.aovivo.veiculos` deve passar de mil. Se vier 0 ou faltar, a demo começa no Replay (veja [Se o ao vivo cair](#se-o-ao-vivo-da-smtr-cair)).
4. **Provoque o modo caos com antecedência (6 a 8 min antes).** O replay anda no ritmo do relógio (1 minuto simulado por minuto real), e o buraco leva **cerca de 5 minutos** para aparecer. Em `/operador`, painel **Modo caos**, deixe a linha **483** e toque em **Remover ônibus**. A resposta diz em quantos minutos o buraco deve aparecer. Se responder "Essa linha não tem ônibus a caminho...", tente outra linha (ex.: 629 ou 557).
5. **Abra as abas antes**, já logado, nesta ordem:
   1. https://builders-day.onrender.com (passageiro)
   2. https://builders-day.onrender.com/operador
   3. https://builders-day.onrender.com/prefeitura
   4. https://builders-day-production.up.railway.app/previsao/gtfs-rt/trip-updates?formato=json
6. **Microfone e som.** Teste o botão **Falar** do Bora e o **Ouvir** uma vez: o navegador pede permissão do microfone só na primeira vez. Use o Chrome ou o Edge (o reconhecimento de voz do navegador não funciona em todos).
7. **Ensaie os textos do Bora** que funcionam bem: "quero ir da Praça Seca para a Saens Peña" e "do Méier para o Centro". **Não use Taquara → Botafogo** na demo: é o caso fraco conhecido das rotas (ver [D-007 em decisoes.md](decisoes.md)).

## O roteiro

### 0:00 a 0:15 · Abertura

> "No Rio, 3 milhões de pessoas por dia esperam o ônibus sem saber quando ele chega, e o centro de controle da Prefeitura só descobre o problema da linha horas depois. O No Ponto prevê a chegada, detecta o que saiu do planejado, usa agentes de IA para investigar, e uma pessoa da operação decide o que é avisado."

### 0:15 a 1:00 · Passageiro (aba 1, sem login)

**Clicar:**
1. Mostre o selo no topo: **"Ao vivo no Rio"** com "N ônibus no GPS agora".
2. **Já sei a minha linha** → linha **483** → sentido → um ponto (ex.: Estação Penha) → **Buscar ônibus**. Toque **Ouvir**.
3. Volte e toque **"Prefere conversar? Fale com o Bora"** → **Falar** → "quero ir da Praça Seca para a Saens Peña".

**Dizer:**
> "Isto é o GPS da SMTR agora, lido a cada 30 segundos. A previsão é do nosso modelo, não da SMTR, que não publica previsão. O botão Ouvir lê em voz alta, para quem tem baixa visão. E o Bora é um agente: procura os pontos, acha a linha direta ou com uma troca e responde falando."

**Plano B:** se o microfone falhar, digite a frase no Bora. Se o Bora demorar mais de 10 s, siga para o operador e diga que ele está buscando; não espere em silêncio.

### 1:00 a 2:00 · O ciclo agêntico (aba 2, `/operador`)

**Clicar:**
1. Na fila, abra o alerta **provocado pelo modo caos** na 483 (o que você criou no checklist). Se ele ainda não chegou, abra o primeiro alerta marcado como **precisa de olho humano**, que fica no topo.
2. Mostre, nesta ordem: a evidência e "Detectado por `regra-buraco-v1`"; **"O que o agente investigou"** (as ferramentas que a IA escolheu chamar); a recomendação da **triagem** (Gemini 3.6 Flash) e o parecer do **Revisor** (Gemini 3.5 Flash-Lite, outro modelo).
3. Toque **Aceitar** (ou ajuste o texto e **Salvar ajuste**).
4. Volte à aba 1, troque o seletor para **Replay**, linha **483**: o **"Aviso da operação para a linha 483"** aparece com "Confirmado por uma pessoa da operação às ...".

**Dizer:**
> "O detector é feito de regras, sem IA, e achou um buraco de intervalo na 483. Quem investiga é outro modelo: a triagem escolhe que ferramentas chamar sobre os dados do instante e propõe o aviso. Um revisor, de um modelo diferente, tenta derrubar a recomendação. Todo número do texto é conferido por código. E quem decide é a operadora: só aviso aprovado por uma pessoa chega ao passageiro, com nome e horário registrados."

> "Este buraco eu provoquei há alguns minutos com o modo caos, que tira ônibus do replay. Por isso a tela diz Replay e mostra o horário simulado."

**Plano B:**
- Alerta do caos não apareceu: use qualquer alerta da fila. O detector encontra comboios, buracos, desvios e atrasos de verdade no replay, sem o caos.
- `ia.disponivel` falso ou triagem "indisponível": diga isso claramente ("a IA está fora agora, e o sistema faz o que deveria: manda a decisão inteira para a pessoa") e decida sozinho. O cartão mostra o motivo.
- O aviso não aparece no passageiro: abra `https://builders-day-production.up.railway.app/avisos?servico=483`, que devolve o mesmo aviso em JSON.

### 2:00 a 2:40 · Prefeitura (aba 3, `/prefeitura`)

**Clicar:**
1. **Visão geral**: os números do dia (previsão dentro de 2 min, ocorrências, linhas afetadas, concordância IA x humano). Aponte o modo **replay** e o horário simulado no topo.
2. **Pergunte aos dados**: toque em uma pergunta pronta, de preferência **"Quais linhas mais atrasaram hoje e em qual trecho?"** ou **"Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu?"**. Mostre o selo **números verificados** e abra **Como cheguei nisso**.
3. Se sobrar tempo: aba **Boletim** (o texto do dia pronto para a imprensa, com download).

**Dizer:**
> "Para a gestão, um agente só de leitura responde com os dados. Ele não escreve HTML nem SQL livre: escolhe entre seis ferramentas e responde em blocos com formato fechado. Cada número é recontado no registro antes de ganhar o selo verificado, e aqui estão as consultas que de fato rodaram. Tudo fica na auditoria."

**Plano B:** se uma pergunta demorar, use outra das 6 prontas (elas vão direto para as análises fixas e são rápidas). Não digite pergunta livre na demo: ela depende do agente e pode levar até ~38 s.

### 2:40 a 3:00 · Fechamento com números honestos (aba 4 e fala)

**Clicar:** a aba do feed `trip-updates?formato=json`.

**Dizer:**
> "Os números, sem enfeite: 80,3% das previsões com erro de até 2 minutos num dia fora do treino, contra 40,9% da linha de base oficial. A meta da Prefeitura é 90%, e ainda não chegamos. E o bônus: publicamos o nosso próprio feed GTFS-realtime Trip Updates, que a SMTR não tem, pronto para Moovit e Google Maps."

## Se o ao vivo da SMTR cair

- A tela do passageiro detecta sozinha: se o feed responde sem ônibus, ou fica mais de 5 min sem minuto novo, aparece o aviso e ela **abre no Replay**, dizendo "Por isso você está vendo um replay gravado de um sábado, com horário simulado".
- **O que dizer:** "O feed da SMTR está fora agora. O sistema percebe, avisa e passa para o replay de um sábado real, com o horário simulado sempre na tela."
- **Nunca** chame o replay de ao vivo, nem em fala. Passar replay por ao vivo desclassifica. Mostre o selo "Replay de um sábado" e o relógio simulado.
- O resto da demo (operador, caos, Prefeitura) já roda no replay, então não muda.

## Limites que não podemos esconder

- Previsão em 80,3% dentro de 2 min, abaixo da meta de 90%. Erra mais entre 10 e 20 min de horizonte e com o ônibus parado no terminal.
- Detector, triagem, caos e Prefeitura rodam **só no replay**. O ao vivo serve à previsão e ao nosso feed.
- "Viagem que não saiu" é detectada ([docs/viagem-nao-saiu.md](viagem-nao-saiu.md)), mas só no replay e sem tratar feriado.
- A concordância IA x operadora (meta 85%) ainda depende da sessão de decisões no `/operador`; use o número que estiver no README e em `GET /operador/concordancia`, não um número de cabeça.
- O feed Trip Updates não traz `trip_id` (o GPS quase nunca traz um que bata com o GTFS): a viagem é identificada por linha e veículo.
- Rotas com no máximo uma troca, só ônibus municipal. Alguns pares de bairros longe (ex.: Taquara → Botafogo) dão rotas fracas.
- A auditoria do chat da Prefeitura fica em arquivo e se perde num novo deploy do backend.

## 5 perguntas prováveis dos jurados

1. **"Isso é ao vivo ou é gravado?"**
   As duas coisas, sempre rotuladas. A tela do passageiro lê o GPS da SMTR agora. O detector e os agentes rodam sobre o replay oficial do desafio, com o horário simulado visível. Nada é fixo no código: tudo é calculado na hora, e um teste garante que nenhum evento usa dado do futuro.

2. **"Onde está o agente? Não é só um prompt?"**
   A triagem decide quais ferramentas chamar em cada alerta (até 6) e o caminho muda de caso para caso; os passos aparecem em "O que o agente investigou". Ela confere o próprio texto em código, um revisor de outro modelo tenta derrubá-la, e confiança baixa ou revisor contra põem o alerta no topo para a pessoa.

3. **"Por que não chegaram nos 90%?"**
   O erro cresce com o horizonte: 97,2% até 5 min, 81,1% de 5 a 10, 63,0% de 10 a 20. Treinamos com dois sábados só. O próximo passo é tratar ônibus parado no terminal e usar mais histórico.

4. **"E se a IA errar e mandar um aviso falso?"**
   Ela não manda nada. Só aviso que uma pessoa da operação aceitou ou ajustou chega ao passageiro, com nome e horário registrados. Se a IA estiver fora, a operadora decide sozinha.

5. **"E a LGPD?"**
   A operação só usa dado de veículo, linha e ponto. O passageiro usa sem login. A posição de quem usa o Bora nunca vai para o modelo, e o nome da operadora também não. Operador e Prefeitura exigem login com papel no Supabase, e as tabelas têm RLS.
