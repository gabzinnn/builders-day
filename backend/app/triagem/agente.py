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


_usar_fallback = True   # desligado na primeira vez que a API recusar o pedido com o fallback


def _chamar(cliente, mensagens: list, sem_ferramentas: bool):
    global _usar_fallback
    pedido = dict(model=MODELO, max_tokens=4000, system=SISTEMA, tools=ferramentas.FERRAMENTAS, messages=mensagens,
                  tool_choice={"type": "none"} if sem_ferramentas else {"type": "auto"},
                  output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA_PARECER}})
    if _usar_fallback:
        try:   # se o modelo recusar o conteúdo, a API refaz no modelo de reserva
            return cliente.beta.messages.create(**pedido, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        except anthropic.BadRequestError as e:   # conta ou modelo sem o recurso: segue sem ele, como o Bora
            print("triagem: fallback recusado, seguindo sem ele:", str(e)[:200])
            _usar_fallback = False
    return cliente.messages.create(**pedido)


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

    def encerrar(situacao, parecer=None, problemas=(), motivo=""):
        return Triagem(id_evento=evento.id_evento, avaliado_em=avaliado_em, modelo_triagem=modelo_usado,
                       situacao=situacao, parecer=parecer, passos=passos, problemas_guarda=list(problemas), motivo=motivo)

    if cliente is None and not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        print("triagem indisponível: ANTHROPIC_API_KEY não configurada")
        return encerrar("indisponivel", motivo="chave da IA não configurada no servidor")
    while True:
        try:
            cliente = cliente or _cliente()
            resposta = ferramentas.investigar(lambda msgs, sem: _chamar(cliente, msgs, sem), mensagens, fontes,
                                              passos, saidas, MAX_FERRAMENTAS)
        except anthropic.AnthropicError as e:   # sem chave, fora do ar, limite: o humano decide sem parecer
            print("triagem indisponível:", repr(e))
            return encerrar("indisponivel", motivo=f"erro da API: {type(e).__name__}: {str(e)[:200]}")
        if resposta is None:
            return encerrar("indisponivel", motivo="o modelo recusou ou a resposta passou do tamanho")
        modelo_usado = resposta.model
        parecer = _ler_parecer(resposta)
        if parecer is None:
            return encerrar("indisponivel", motivo="resposta da IA fora do formato esperado")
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
