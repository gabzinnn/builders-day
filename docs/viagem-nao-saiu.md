# Viagem que não saiu (detector, Nível 2)

Regra `regra-nao-saiu-v1` em `backend/app/eventos/regras.py` (`Detector._nao_saiu`), tipo `viagem_nao_realizada` no `eventos.csv`.

## O que ela compara

- **Planejado:** o GTFS do Rio é por frequência (`frequencies.txt`): "das 10h às 11h, um ônibus a cada 10 min" em cada traçado (`shape_id`). Isso fica em `backend/modelo/frequencias.json` (versionado, 342 kB), gerado por `python -m scripts.gerar_frequencias` a partir do GTFS oficial. Usa o calendário do dia: sábado (`S_REG`), dia útil ou domingo. Feriado não é tratado.
- **Realizado:** uma "saída" é um ônibus do traçado passando por um ponto dos primeiros 2 km dele, pelas mesmas passagens do detector (regra do instante: `datetime < T` e `minuto_utc < T`). O traçado vem do `shape_id` do GPS, nunca do `trip_id`.

Alerta quando a próxima saída esperada (última saída vista + intervalo programado) passou há mais de **15 min** e nada saiu.

## Contra falso positivo

- O traçado precisa ter **uma saída vista** antes no GPS. Sem isso pode ser só falta de GPS no começo do traçado.
- A **linha precisa ter algum ônibus com GPS** na última meia hora (senão é falta de dado, não viagem perdida).
- **Nenhum ônibus do traçado nos primeiros 1,5 km** com GPS dos últimos 5 min (se tem, está saindo atrasado).
- Ônibus mais adiante que, pelo tempo típico do trecho, saiu depois da hora esperada conta como a viagem (saiu atrasado e o GPS falhou no começo).
- Programação de menos de 10 min fica de fora: aí quem cobre é o **buraco de intervalo**.
- No máximo **1 alerta por linha por hora**, para não inundar o `/operador`.

## Confiança e triagem

Uma viagem perdida: 0,55 (fica no `eventos.csv`, abaixo do corte 0,6 da triagem). Duas seguidas: 0,7; três: 0,8. O mesmo evento sobe de confiança e, ao passar do corte, entra na fila da triagem (`operacao.py`, vale para qualquer regra). A triagem (Claude ou Gemini, D-014), o `/operador` e a `/prefeitura` (Ocorrências, chat) já tratavam o tipo `viagem_nao_realizada`.

No replay do caso principal (70 min de GPS) a regra marcou 42 viagens em 42 linhas, 5 delas com duas ou mais seguidas. Os horários do texto são os do relógio simulado do replay, como nos outros eventos. O detector roda só no replay (`Operacao` usa o modo replay).

Testes: `backend/tests/test_nao_saiu.py`.
