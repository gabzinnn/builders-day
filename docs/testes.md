# Testes do backend

## Como rodar (um comando)

```bash
cd backend
pip install -r requirements-dev.txt   # uma vez: pytest, pytest-cov e httpx
python -m pytest                      # roda tudo e mostra a cobertura por arquivo
```

A configuração está em `backend/pytest.ini` (pasta `tests/`, cobertura de `app/`). O GitHub Actions roda o mesmo comando em todo PR que mexe no backend (`.github/workflows/testes-backend.yml`).

Em 28/11/2026: **180 testes, ~6 s, 85% de cobertura**.

## Regras dos testes

- **Determinísticos e offline.** Nenhum teste usa rede, chave de API ou crédito de IA. Supabase, SMTR e os modelos (Claude ou Gemini) são trocados por fakes (`monkeypatch` ou um cliente falso que devolve respostas roteirizadas).
- **Dados sintéticos e pequenos.** A previsão, o detector e as rotas usam um traçado reto de 3 km com pontos a cada 500 m ou 1 km, para que o resultado esperado dê para conferir de cabeça.
- **Um arquivo por núcleo**, com uma docstring no topo dizendo o cenário, e nomes de teste que dizem o comportamento (`test_conta_comum_nao_entra_na_area_do_operador`).
- Funcionalidade nova entra com teste no mesmo PR.

## O que cada arquivo cobre

| Núcleo | Arquivo |
| --- | --- |
| Previsão de chegada (projeção no traçado, tempo típico por trecho, posição velha) | `test_previsao.py` |
| Rotas HTTP da previsão (validação, 404/422, feed em JSON marcado como simulado) | `test_api_previsao.py` |
| GTFS-realtime: decodificador protobuf, leitura do vehicle-positions, nosso feed Trip Updates | `test_gtfsrt.py`, `test_previsao.py` |
| Detector de eventos por regras (atraso, comboio, buraco, desvio) | `test_eventos.py` |
| Viagem que não saiu (programação do GTFS contra as saídas no GPS) | `test_nao_saiu.py` |
| Triagem e revisor com modelo diferente, cliente falso | `test_triagem.py`, `test_revisor.py` |
| Fluxo de ponta a ponta: detector, fila, triagem, operador, CSVs da entrega | `test_operador.py`, `test_entregas.py` |
| Guards e LGPD (401 sem token, 403 sem papel, 503 sem configuração, limite por IP, sem e-mail guardado) | `test_guards.py`, `test_supabase.py` |
| Provedor de IA trocável (Claude ou Gemini) | `test_llm.py` |
| Área da Prefeitura: blocos do chat validados por esquema, números recontados, auditoria | `test_prefeitura.py`, `test_agente_prefeitura.py` |
| Planejador de rotas (diretas e com troca) | `test_rotas.py` |
| Bora (agente do cidadão) com cliente falso | `test_bora.py` |
| Conta do passageiro e agenda (inclui envio pelo Brevo e Resend com cliente HTTP falso) | `test_conta.py`, `test_agenda.py` |
| E-mail de aviso em HTML na identidade visual (escape, botão, rodapé, multipart com texto simples) | `test_email_html.py` |
| Modo caos (cenário sintético para a demonstração) | `test_caos.py` |
