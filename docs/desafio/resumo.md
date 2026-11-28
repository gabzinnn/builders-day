# Resumo do desafio e das regras (notas do time, 28/11/2026)

Fonte: github.com/jucmaluco/builders-day-rio (README.md, mobilidade/*.md, guias, referencias/*.csv, Anexo I p.32-40). Lido em 28/11/2026.

## Agenda (sábado 28/11/2026, hora do Rio)
9h credenciamento · 9h30 abertura · 10h início dos projetos · 12h almoço · 13h mentoria
**17h30 prazo** (formulário: links do repo público e do deploy; entregas progressivas valem, vale a última) · 18h30 cinco finalistas, **6 min** cada + perguntas (corte duro) · 19h30 premiação.
Formulário: https://docs.google.com/forms/d/e/1FAIpQLSdBs-RZyUduOSETvLcDPThAwruipFZmi1lCkE7s1FHh0KYNcQ/viewform

## Regras que desclassificam
- Repo criado e 1º commit **depois das 10h de 28/11**; histórico de commits é revisado.
- Repo **público** no GitHub até o fim da avaliação.
- **Deploy obrigatório**, testável por alguém de fora sem ajuda. Só localhost = desclassifica. **Resultado fixo no código apresentado como ao vivo = desclassifica.**
- Times até 4, uma entrega. Ferramentas de IA liberadas. Sem scraping.
- Mobilidade: tentar descobrir datas reais ou baixar chegadas da API para os casos = desclassifica.

## README obrigatório do time
Nome do time, integrantes, trilha (Prefeitura do Rio), problema (quem tem a dor, como resolve hoje, custo), resumo, arquitetura/abordagem (como os agentes atuam, onde entra a decisão humana, como a IA foi usada para construir), o que veio pronto (libs, templates, dados), deploy (link + exemplo: o que fazer, qual entrada, onde conferir), vídeo ≤60 s opcional. Para a triagem: dizer no README qual modelo detecta e qual tria (mesmo modelo com outro prompt não vale).

## Rubrica (nota 1-5 × multiplicador, total 100; empate → Impacto Real)
| Critério | × | Máx | Nota 5 |
|---|---|---|---|
| Impacto Real | 6 | 30 | Pronto para usar; impacto imediato. Usuário = cidadão e servidor que opera. |
| Fluxo Agêntico | 4 | 20 | Agentes fazem de ponta a ponta; cada decisão rastreável; sabem quando chamar o humano. (4 = várias etapas e ferramentas, agente confere o próprio resultado, revisão humana bem encaixada) |
| Produto | 3 | 15 | Jurado sabe começar, conclui na 1ª tentativa, sabe usar o resultado |
| Engenharia | 3 | 15 | Pronto p/ produção, escalável, auditável; (4 = robusto, lida com dado ruidoso) |
| Ideia | 2 | 10 | Genuinamente nova |
| Apresentação | 2 | 10 | Pitch impecável, demo ao vivo, honesto sobre hoje vs. próximos passos |

Conta como agêntico: agente lê/consulta base, decide próximo passo, devolve resultado conferido; vários agentes revisando um ao outro; pede confirmação humana em decisão arriscada e registra; usa ferramentas reais (API, banco, planilha). Não conta: chat sobre prompt, resumo de texto, sequência fixa de prompts, IA só gerando texto da tela.

## O desafio (3 níveis, na ordem)
1. Previsão de chegada veículo→ponto. Meta ≤2 min em 90%.
2. Detector de eventos: atraso, viagem que não saiu, mudança de itinerário (desvio), comboio, buraco de intervalo. Cada um com hora, linha, veículo, evidência. Alerta em ≤2 min. Evento é candidato, não fato: precisa de evidência e confiança.
3. Triagem por **modelo diferente** do detector (outro modelo/fornecedor, ou detector por regras + LLM na triagem). Confiança, recomendação de avisar ou não, texto sugerido. Operador (pessoa do time) aceita/rejeita/ajusta; decisão registrada. Meta 85% concordância.
Bônus: feed GTFS-realtime (Trip Updates, Vehicle Positions, Service Alerts).
Anexo I pede ainda: atualização ~30 s, interface web do CCO, nível de comunicação (alerta genérico vs. ativo a afetados), retroalimentação do modelo com decisões humanas, indicadores de regularidade/pontualidade, APIs abertas, disparo WhatsApp.

## Entregas
| Item | Obrig. | Formato |
|---|---|---|
| Produto publicado | Sim | deploy + exemplo no README; se replay, mostrar horário simulado |
| previsoes-caso-adicional.csv | Sim | `feita_em,id_veiculo,stop_id,chegada_prevista` (UTC, `Z`) |
| previsoes-caso-principal.csv | Sim | idem; pedido em branco conta erro |
| eventos.csv | pesa | `id_evento,detectado_em,tipo,servico,id_veiculo,stop_id,descricao,evidencia,confianca,modelo_detector` |
| decisoes.csv | pesa | `id_evento,avaliado_em,modelo_triagem,confianca_triagem,recomendacao,texto_sugerido,justificativa,decisao_humana,operador,decidido_em,texto_final` |

Exemplos dos modelos: tipos `buraco`, `comboio`, `desvio`; modelo_detector `regra-intervalo-v1`, `distancia-ao-shape-v2`; recomendacao `avisar`/`nao_avisar`; decisao_humana `aceitou`/`rejeitou`/`ajustou`; operador "Ana (time)"; evidencia cita arquivo + veículos + horários ("gps.jsonl.gz: passagens de SA-00412 às 13:37:10Z e de SA-01877 às 14:08:22Z neste ponto"); confianca 0-1. Ids como texto (linha `006`).

## Nota de previsão
- Pedido = próximos 15 pontos à frente de cada veículo com registro no traçado até 5 min antes de feita_em; um ponto não se repete por veículo.
- Conta só pedido com resposta conhecida: chegada observada do veículo no ponto **depois de feita_em e até 20 min**; vale a primeira. Sem previsão = erro. Chave feita_em+id_veiculo+stop_id, 1ª linha vale.
- Nota = fração com |erro| ≤ 2 min. Script também separa 0-5, 5-10, 10-20 min.
- Referências caso principal: baseline 41,4%; regra "1,3 min por ponto à frente" 46,0% (<46% = não usa os dados). Adicional (371): baseline 29%.
- Regra de dados: registro usável em feita_em se `datetime < feita_em` E `minuto_utc` (recebimento) < feita_em. Nos casos os arquivos já terminam antes; no histórico/exemplos tem que aplicar.

## Acervos
- **caso-principal**: gps-sabado-a.jsonl.xz (910k reg, 4.103 veíc), gps-sabado-b.jsonl.xz (889k, 4.112). Datas trocadas para 03/01/2026 e 10/01/2026; veículos recodificados `SA-xxxxx`/`SB-xxxxx`. GPS cobre 10h-11h10 Rio (13:00-14:10Z). Pedidos todos às **14:10:00Z** (21.068 em 03/01, 21.412 em 10/01), horizonte 20 min. 42.480 pedidos, 3.304 veículos, 300 linhas. Colunas pedidos: `feita_em,id_veiculo,servico,stop_id,stop_name,chegada_prevista`.
- **caso-adicional**: linha 371 (Praça Seca - Praça Tiradentes), sábado A, 8.055 reg, 28 veíc, 226 pedidos/16 veíc. Não aparece no principal.
- **historico**: 07, 14, 21/11/2026, 10h-11h30 Rio (13:00-14:30Z), rede inteira, ~1,2M reg/dia (xz ~16 MB) + chegadas-observadas (csv.gz ~0,8 MB, 71-78k chegadas/dia). 222.870 chegadas no total. Para validar: montar pedidos a partir das chegadas.
- **exemplos** (recortes de 21/11, pedidos às 10h20,10h30,...,11h10): 629 (baseline 45,2%), 557 (38,3%), 483 (26,1%), 867 (46,9%), 863 circular (42,6%). Guias trazem intervalos medianos, comboios (<2 min) e buracos (>2× mediana) por sentido para conferir o detector. Ex.: 483 sentido Penha maior intervalo 46,9 min; 867 sentido Campo Grande mediana 1,3 min com 8 comboios.
- **referencias**: gtfs_schedule.zip (25 MB), anexo PDF, modelos CSV.
- **scripts**: exemplo_ler_dados.py, exemplo_juncao.py (shape→trips→stop_times→stops), baseline_previsao.py (linha reta ×1,3 / velocidade média 5 min limitada 8-40 km/h; descarta t < m-600 ou t > m+120), avaliar_previsao.py, chegadas_observadas.py (numpy), baixar_gps.py. Stdlib Python ≥3.9.

## Campos do GPS
Arquivo jsonl, uma linha por minuto: `{"minuto_utc": ..., "registros": [...]}`. Registro: `id_veiculo`, `modo` (onibus/vlt), `servico` (texto, zeros à esquerda, letras, às vezes vazio), `sentido` (ida/volta/circular/vazio 10%), `direction_id` (nulo 92%; não presumir ida=0, usar shape_id→trips.txt), `latitude`, `longitude`, `velocidade` (provável km/h, 31% zero, até 999), `datetime` (UTC, relógio pode estar errado), `route_id` (nulo 52%), `trip_id` (47% preenchido, 16% bate), `shape_id` (78% válido).

## Qualidade dos dados (21/11)
Duplicado idêntico 0,7% · mesmo veículo+datetime 4,1% · 225/3.965 veículos trocam de serviço na janela · sem shape válido 22% · >60 m do traçado 7% dos com traçado · relógio ~3 h errado 0,4% · registros antigos reenviados · fora do município 0,2% · 161 velocidades >100 · intervalo mediano 10 s, p90 27 s. GTFS: 485/494 linhas por frequência (stop_times relativos ao início; intervalo em frequencies.txt); sábado = calendar saturday=1. VLT sem shape. Sem BRT.

## Algoritmo das chegadas observadas (gabarito)
1. Ordena por datetime, remove repetidos, separa trechos contínuos com mesmo shape_id. 2. Descarta shape inexistente no GTFS. 3. Projeta cada ponto no shapes.txt → distância ao longo (m). 4. Projeta cada GPS; >60 m do traçado é ignorado e quebra a sequência. 5. Par de registros seguidos com Δt ≤ 90 s e Δd ≤ 1.500 m: cada ponto entre as duas distâncias recebe chegada por interpolação linear. 6. Um ponto por volta; recuo >400 m inicia nova volta.
Precisão vs. registro <20 m do ponto: mediana 2 s, p90 9 s, p95 14 s. É passagem, não parada. Ausência de chegada não prova que não passou.
**Implicação**: prever com a mesma geometria (distância ao longo do shape) e tempos típicos por trecho/hora aprendidos do histórico tende a casar com o gabarito.

## Dados ao vivo (só demo)
API https://its.mobilidade.rio/v1/geolocalizacao/veiculos (1 min por consulta, 5 req/s; docs /docs). GTFS-RT beta: https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions. Citar fonte "SMTR, Prefeitura do Rio de Janeiro". BigQuery `rj-smtr.monitoramento` tem histórico completo.
