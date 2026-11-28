# Boas práticas de código

Escrito para quem está começando. Na dúvida, prefira o jeito mais simples que funciona.

## Simplicidade primeiro

- **Antes de escrever, procure.** A função pode já existir no projeto ou na biblioteca padrão.
- **Não crie o que ninguém pediu.** Nada de "deixar pronto para depois". Depois a gente faz.
- **Uma função, uma tarefa.** Se precisa de "e" para descrever o que ela faz, talvez sejam duas.
- **Nome bom dispensa comentário.** `minutos_ate_chegada` é melhor que `m2`.
- Comentário explica o **porquê**, não o quê.

## Dados deste desafio (armadilhas conhecidas)

- **Identificadores são texto.** `servico`, `stop_id`, `id_veiculo`, `shape_id`: nunca converta para número. A linha `006` vira `6` e quebra tudo.
- **Horários sempre em UTC**, formato ISO com `Z`: `2026-01-03T14:13:30Z`. Converter para hora do Rio (UTC−3) só na tela.
- **Regra do que se pode usar:** um registro de GPS só vale para uma previsão feita em `feita_em` se `datetime < feita_em` **e** `minuto_utc < feita_em`. Quem simula o tempo aplica essa regra sempre.
- **GPS tem ruído.** Descarte repetidos, posição fora do município, relógio errado (compare `datetime` com `minuto_utc`) e velocidade absurda.
- **Ligue GPS ao GTFS pelo `shape_id`**, não pelo `trip_id` (que quase nunca bate).
- **Evento é candidato, não fato.** Todo evento leva evidência (arquivo, veículos, horários) e confiança de 0 a 1.

## Erros

- Trate erro onde dá para fazer algo útil com ele. Não engula erro em silêncio (`except: pass` é proibido).
- Mensagem de erro para o usuário é clara e em português. Detalhe técnico vai para o log, não para a tela.

## Testes

- Lógica que tem conta ou decisão (previsão, detector) tem pelo menos **um teste rodável** que falha se a lógica quebrar.
- Para a previsão, o teste de verdade é o script oficial `avaliar_previsao.py` nos exemplos com saída conhecida. Anote o resultado em [decisoes.md](decisoes.md) quando melhorar.

## Honestidade

- Nunca coloque resultado fixo no código fingindo que foi calculado. Isso desclassifica.
- No README e na apresentação, diga o que funciona hoje e o que é próximo passo.

## Git

- Commits pequenos, mensagem em português dizendo o que mudou.
- Nunca commite segredo nem dados grandes (veja [seguranca-lgpd.md](seguranca-lgpd.md)).
