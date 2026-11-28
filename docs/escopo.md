# Escopo do produto

Definido pelo Gabriel em 28/11/2026. **A ordem importa:** primeiro tudo o que o case obriga, funcionando no deploy. Só depois os extras, e só quando o Gabriel pedir.

## 1. Obrigatório (começamos por aqui)

O que o desafio pede, na ordem dos níveis. Detalhes em [desafio/resumo.md](desafio/resumo.md).

1. **Deploy público** testável por alguém de fora.
2. **Nível 1, previsão de chegada:** para um veículo e um ponto, quando ele chega. Entregas `previsoes-caso-principal.csv` e `previsoes-caso-adicional.csv`.
3. **Nível 2, detector de eventos:** atraso, viagem que não saiu, desvio, comboio e buraco de intervalo, cada um com hora, linha, veículo, evidência e confiança. Entrega `eventos.csv`.
4. **Nível 3, triagem:** Claude avalia cada alerta, diz a confiança e sugere se avisa e com que texto. O operador aceita, rejeita ou ajusta, e a decisão fica registrada. Entrega `decisoes.csv`.
5. **README do time** com tudo o que o evento exige.

## 2. Extras (depois do obrigatório, só quando o Gabriel pedir)

Ninguém começa um extra por conta própria. Cada um, quando for a hora, passa pelo Gabriel (desenho e stack) antes do código.

### 2.1 Acessibilidade para pessoas com deficiência visual

O produto fala: lê a previsão e os alertas em voz alta e funciona com leitor de tela. Regras em [acessibilidade.md](acessibilidade.md).

O básico (HTML semântico, botão "Ouvir", contraste) já entra junto com a tela do passageiro do obrigatório, porque é barato e desfazer depois custa mais. O resto vem como extra.

### 2.2 Agenda do passageiro com notificação

- O passageiro monta a sua agenda: quais ônibus (linha, ponto, sentido) ele pega e em quais dias e horários.
- Ele recebe uma notificação quando o ônibus estiver chegando, por e-mail ou WhatsApp (canal a decidir).
- Usa a previsão do Nível 1 como base.

**Atenção à LGPD:** isso exige guardar e-mail ou telefone do passageiro, e hoje a regra em [seguranca-lgpd.md](seguranca-lgpd.md) diz que o passageiro é anônimo. Antes de implementar, a regra precisa mudar, com a aprovação do Gabriel: consentimento explícito, opção de apagar a conta e os dados, e coleta só do canal escolhido.

### 2.3 Rotas alternativas

- Quando houver um empecilho no caminho que o passageiro já costuma fazer (evento do Nível 2 aprovado pelo operador, como desvio, viagem que não saiu ou buraco de intervalo), o produto sugere outra rota.
- Usa o GTFS (linhas e pontos próximos) e as previsões em tempo real.
- Combina com a agenda (2.2): o "caminho que ele já pega" vem dela.
