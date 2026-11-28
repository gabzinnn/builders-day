# Boas práticas de código

Escrito para quem está começando. Na dúvida, prefira o jeito mais simples que funciona.

## Simplicidade primeiro

- **Antes de escrever, procure.** A função pode já existir no projeto ou na biblioteca padrão.
- **Não crie o que ninguém pediu.** Nada de "deixar pronto para depois". Depois a gente faz.
- **Uma função, uma tarefa.** Se precisa de "e" para descrever o que ela faz, talvez sejam duas.
- **Nome bom dispensa comentário.** `minutos_ate_chegada` é melhor que `m2`.
- Comentário explica o **porquê**, não o quê.

## Reusar antes de criar

Regra do Gabriel (28/11) para manter a qualidade do código alta. Vale para pessoas e para o Claude de cada pessoa: **antes de criar um componente ou um endpoint, procure o que já existe.**

**No frontend, componentes:**

1. Olhe `frontend/components/` e a pasta da tela em que você está (`frontend/app/...`).
2. Busque pelo que o componente mostra, não só pelo nome: `grep -rni "previs\|etiqueta\|botao" frontend/app frontend/components`.
3. Achou algo parecido? **Reaproveite.** Se falta pouco, **generalize** com uma prop nova (ex.: `variante`, `tamanho`) em vez de copiar o arquivo.
4. Componente que estava numa tela só e passou a ser usado por outra vai para `frontend/components/`.

**No backend, endpoints:**

1. Olhe `backend/app/routes/` (um arquivo por assunto) e as funções de `frontend/lib/api.ts`, que listam tudo o que o frontend já chama.
2. Busque pelo recurso: `grep -rn "@router\.\(get\|post\|put\|delete\)" backend/app/routes`.
3. Já existe um endpoint que devolve o dado, ou quase? **Use ou adapte levemente**: um parâmetro opcional, um campo a mais na resposta, sem quebrar quem já usa. Crie um endpoint novo só quando o assunto é outro.
4. Mudar o formato de um endpoint que o frontend já usa é decisão grande ([processo.md](processo.md)): campo novo opcional pode, trocar ou remover campo passa pelo Gabriel.
5. Endpoint adaptado continua com o mesmo guard ([seguranca-lgpd.md](seguranca-lgpd.md)). Se o uso novo pede outra permissão, é outro endpoint.

**No PR:** diga em uma linha o que você procurou e o que reaproveitou ou adaptou. Se criou algo novo, diga por que o que existia não servia.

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
