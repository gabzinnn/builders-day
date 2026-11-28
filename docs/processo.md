# Processo: como decidimos e como as regras mudam

Este arquivo explica **quem decide o quê**. Se tiver dúvida se algo é "grande", trate como grande e pergunte.

## 0. Antes de tudo: entenda o problema

O contexto completo do desafio (enunciado, regras, rubrica, dados, formatos de entrega) está em [desafio/](desafio/README.md). Leia o [resumo](desafio/resumo.md) antes da primeira tarefa. Na dúvida sobre uma regra do evento, o arquivo oficial em `desafio/` vale mais que a memória de qualquer pessoa ou do Claude.

## 0.1 Antes de criar, procure

Para manter a qualidade do código alta, ninguém cria componente ou endpoint sem antes procurar um que já exista ou que dê para generalizar ou adaptar de leve. O passo a passo está em [boas-praticas.md](boas-praticas.md#reusar-antes-de-criar), e o PR diz o que foi reaproveitado.

## 1. Decisões grandes passam pelo Gabriel

Uma decisão é **grande** quando é difícil de desfazer depois ou muda como o sistema todo funciona. Exemplos:

- Escolher ou trocar linguagem, framework ou banco de dados.
- Escolher onde fazer o deploy (Vercel, Render, AWS etc.).
- Criar um serviço novo (mais um backend, uma fila, um worker).
- Adicionar uma dependência pesada (uma biblioteca de ML, um ORM).
- Mudar o formato de um CSV de entrega ou de um endpoint que o frontend usa.
- Escolher qual modelo de IA detecta e qual faz a triagem.

**Como fazer:**

1. Escreva a proposta curta: o problema, 2 ou 3 opções, prós e contras, e qual você recomenda.
2. Mostre ao Gabriel e **espere o "ok"**.
3. Registre a decisão em [decisoes.md](decisoes.md) com data e motivo.

Decisões pequenas (nome de variável, organizar uma função, cor de um botão) não precisam de aprovação. Só siga as boas práticas.

## 2. Regra nova é registrada

Quando surgir uma regra nova (por exemplo: "toda previsão é gravada em UTC com `Z`"), escreva no `.md` que fala do assunto, **no mesmo commit** do código que a usa.

- Regra de código → [boas-praticas.md](boas-praticas.md)
- Regra de pastas → [estrutura-de-pastas.md](estrutura-de-pastas.md)
- Regra de segurança ou dados pessoais → [seguranca-lgpd.md](seguranca-lgpd.md)
- Regra de acessibilidade → [acessibilidade.md](acessibilidade.md)
- Regra de tela, componente ou chamada à API no frontend → [frontend/](frontend/README.md)
- Decisão de arquitetura → [decisoes.md](decisoes.md)

Se a regra não cabe em nenhum, pergunte ao Gabriel onde colocar antes de criar um arquivo novo.

## 3. Mudar uma regra existente exige perguntar

Não edite, apague ou "flexibilize" uma regra que já está escrita sem perguntar ao Gabriel. Isso vale mesmo quando a regra parece atrapalhar.

**Como fazer:** diga qual regra, por que ela atrapalha e o que você propõe no lugar. Espere a resposta. Depois que ele aprovar, atualize o `.md` e registre em [decisoes.md](decisoes.md) se for algo grande.

## 4. Memória da IA vira docs

A memória do projeto é de todos. Cada pessoa usa o seu Claude, e a memória de um não chega ao outro. Por isso:

- **Tudo o que o Claude salvar na memória do projeto também é escrito no `.md` certo em `docs/`** (decisão, regra, escopo, armadilha dos dados, configuração), e sobe no mesmo PR da tarefa.
- Use a tabela do item 2 para saber em que arquivo colocar. Se não couber em nenhum, pergunte ao Gabriel.
- Não vai para os docs o que é pessoal de uma máquina, como caminho de pasta ou conta do Git. Nunca segredo.
- Na volta, o hook de pull ([gitflow.md](gitflow.md)) faz o Claude dos outros ler o que mudou e atualizar a própria memória.

## 5. Commits, branches e push

- Uma pessoa por área, registrada no [quadro.md](quadro.md). Antes de começar, veja se alguém já está na mesma área.
- Todo trabalho segue o [gitflow.md](gitflow.md): branch por tarefa, PR com merge feito pelo próprio Claude por padrão, nada direto na `main`.
- Commit e push só quando a pessoa pedir.
- Antes de commitar: o código roda? Não tem segredo no diff (`git diff --staged`)?

## 6. Prioridade do dia (prazo 17h30)

Faça na ordem. Não comece o próximo nível sem o anterior funcionando no deploy.

1. Deploy público mínimo no ar (mesmo que simples).
2. Nível 1: previsão + os dois CSVs de entrega.
3. Nível 2: detector de eventos + `eventos.csv`.
4. Nível 3: triagem + tela do operador + `decisoes.csv`.
5. Bônus (GTFS-realtime) só se sobrar tempo.
