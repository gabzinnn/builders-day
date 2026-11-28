"""Agente de triagem (Nível 3): investiga um evento com ferramentas e sugere se vale avisar.

Fluxo: o modelo escolhe quais ferramentas chamar (até MAX_FERRAMENTAS) -> devolve um parecer em JSON
-> a guarda confere o texto (números com fonte, tamanho) -> se reprovar, o agente corrige uma vez
-> se reprovar de novo, o alerta vai sem texto e marcado para o humano.
O detector é por regras; aqui é um modelo de linguagem: modelos diferentes, como o desafio exige.
"""
import datetime as dt
import json
import os

import anthropic
from pydantic import ValidationError

from app.triagem import ferramentas, guarda
from app.triagem.modelos import SCHEMA_PARECER, Evento, Parecer, Passo, Triagem

MODELO = os.getenv("MODELO_TRIAGEM", "claude-sonnet-5-5")
MAX_FERRAMENTAS = 6
LIMITE_CONFIANCA = 0.5

SISTEMA = """Você é o agente de triagem do Centro de Operações de ônibus do Rio (SMTR).
Um detector por regras encontrou um evento candidato (atraso, viagem que não saiu, desvio, comboio ou
buraco de intervalo). Evento é candidato, não fato. Investigue com as ferramentas antes de concluir:
escolha só as que ajudam neste caso. Uma operadora humana decide no fim; você recomenda.

Política:
- Recomende avisar só quando a informação muda a vida de quem está no ponto (ex.: buraco grande sem
  ônibus chegando logo). Comboio sem buraco atrás normalmente não merece aviso.
- GPS velho ou fora do traçado reduz a confiança: prefira nao_avisar com acao verificar_veiculo.
- Use decisoes_parecidas para seguir o critério que a operadora já usou.
- texto_sugerido é lido em voz alta para passageiros, inclusive cegos: até 140 caracteres, comece pela
  linha e o sentido ou ponto, diga a próxima chegada em minutos ("cerca de 6 minutos", nunca "00:06"),
  sem siglas nem jargão (nada de headway, shape, GPS). Hora, se houver, na hora do Rio.
- Todo número do texto precisa vir do evento ou das ferramentas. Não invente números.
- Se recomendar nao_avisar, deixe texto_sugerido vazio.
- confianca_triagem vai de 0 a 1. Marque precisa_olho_humano quando estiver em dúvida ou o caso for
  arriscado.
- justificativa: 1 ou 2 frases citando a evidência que você conferiu."""


def _agora_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cliente() -> anthropic.Anthropic:
    # Chave só no ambiente do backend (Railway), nunca no frontend.
    return anthropic.Anthropic(timeout=30.0, max_retries=1)


def _chamar(cliente, mensagens: list, sem_ferramentas: bool):
    return cliente.beta.messages.create(
        model=MODELO,
        max_tokens=4000,
        system=SISTEMA,
        tools=ferramentas.FERRAMENTAS,
        tool_choice={"type": "none"} if sem_ferramentas else {"type": "auto"},
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA_PARECER}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",   # se o modelo recusar, a API refaz no modelo de reserva
        messages=mensagens,
    )


def _ler_parecer(resposta) -> Parecer | None:
    texto = next((b.text for b in resposta.content if b.type == "text"), "")
    try:
        parecer = Parecer.model_validate(json.loads(texto))
    except (json.JSONDecodeError, ValidationError):
        return None
    parecer.confianca_triagem = min(1.0, max(0.0, parecer.confianca_triagem))
    return parecer


def triar(evento: Evento, fontes: ferramentas.Fontes, avaliado_em: str | None = None, cliente=None) -> Triagem:
    """Investiga o evento e devolve o parecer com o registro de cada passo."""
    avaliado_em = avaliado_em or _agora_iso()
    mensagens = [{"role": "user", "content": "Triagem deste evento:\n" + evento.model_dump_json()}]
    passos: list[Passo] = []
    saidas: list = [evento.model_dump()]
    modelo_usado, correcoes = MODELO, 0

    def encerrar(situacao, parecer=None, problemas=()):
        return Triagem(id_evento=evento.id_evento, avaliado_em=avaliado_em, modelo_triagem=modelo_usado,
                       situacao=situacao, parecer=parecer, passos=passos, problemas_guarda=list(problemas))

    if cliente is None and not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        print("triagem indisponível: ANTHROPIC_API_KEY não configurada")
        return encerrar("indisponivel")
    while True:
        try:
            cliente = cliente or _cliente()
            resposta = _chamar(cliente, mensagens, sem_ferramentas=len(passos) >= MAX_FERRAMENTAS)
        except anthropic.AnthropicError as e:   # sem chave, fora do ar, limite: o humano decide sem parecer
            print("triagem indisponível:", repr(e))   # vai para a fila sem parecer; o humano decide
            return encerrar("indisponivel")
        modelo_usado = resposta.model
        if resposta.stop_reason in ("refusal", "max_tokens"):
            return encerrar("indisponivel")
        mensagens.append({"role": "assistant", "content": resposta.content})

        chamadas = [b for b in resposta.content if b.type == "tool_use"]
        if chamadas:
            resultados = []
            for c in chamadas:
                saida = ferramentas.executar(fontes, c.name, c.input)
                saidas.append(saida)
                passos.append(Passo(ordem=len(passos) + 1, ferramenta=c.name, entrada=c.input,
                                    resumo_saida=ferramentas.resumir(saida), erro="erro" in saida))
                resultados.append({"type": "tool_result", "tool_use_id": c.id,
                                   "content": json.dumps(saida, ensure_ascii=False), "is_error": "erro" in saida})
            mensagens.append({"role": "user", "content": resultados})
            continue

        parecer = _ler_parecer(resposta)
        if parecer is None:
            return encerrar("indisponivel")
        problemas = guarda.conferir(parecer.texto_sugerido, saidas)
        if problemas and correcoes == 0:
            correcoes += 1
            mensagens.append({"role": "user", "content": "A conferência automática reprovou o texto: "
                              + "; ".join(problemas) + ". Corrija e devolva o parecer de novo."})
            continue
        if problemas:   # segunda reprovação: sem texto, e a operadora olha
            parecer.texto_sugerido = ""
            parecer.precisa_olho_humano = True
            return encerrar("texto_reprovado", parecer, problemas)
        if parecer.confianca_triagem < LIMITE_CONFIANCA:
            parecer.precisa_olho_humano = True
        return encerrar("ok", parecer)
