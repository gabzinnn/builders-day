"""Revisor (advogado do diabo): um segundo agente, com OUTRO modelo, tenta derrubar a recomendação da triagem.

Usa as mesmas ferramentas para conferir os pontos fracos (GPS velho, ônibus que já passou ou está chegando,
decisões anteriores da operadora). Discordância forte põe o alerta no topo da fila, para o humano.
"""
import json
import os

import anthropic
from pydantic import ValidationError

from app.triagem import ferramentas
from app.triagem.modelos import SCHEMA_REVISAO, Evento, Parecer, Passo, Revisao

MODELO_REVISOR = os.getenv("MODELO_REVISOR", "claude-haiku-5-5")
MAX_FERRAMENTAS = 4
FORCA_PARA_CHAMAR_HUMANO = 0.6

SISTEMA = """Você revisa a triagem de um alerta de ônibus no Rio, feita por outro agente.
Seu papel é tentar derrubar a recomendação: procure evidência contra ela com as ferramentas
(GPS velho ou fora do traçado, ônibus que já passou ou está chegando, buraco que já fechou,
decisões anteriores da operadora em casos parecidos). Confira só o que pode mudar a conclusão.
Se não achar nada forte, concorde. Não invente dado: cite o que as ferramentas mostraram.
- concorda: true se a recomendação se sustenta.
- forca: de 0 a 1, quanto a sua evidência contra pesa (0 quando concorda).
- argumento: 1 ou 2 frases, para a operadora ler."""


def _chamar(cliente, mensagens, sem_ferramentas):
    return cliente.messages.create(
        model=MODELO_REVISOR, max_tokens=2000, system=SISTEMA, tools=ferramentas.FERRAMENTAS,
        tool_choice={"type": "none"} if sem_ferramentas else {"type": "auto"},
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA_REVISAO}},
        messages=mensagens,
    )


def revisar(evento: Evento, parecer: Parecer, fontes: ferramentas.Fontes, cliente=None) -> Revisao:
    pedido = {"evento": evento.model_dump(), "recomendacao_da_triagem": parecer.model_dump()}
    mensagens = [{"role": "user", "content": "Revise esta triagem:\n" + json.dumps(pedido, ensure_ascii=False)}]
    passos: list[Passo] = []
    indisponivel = Revisao(modelo_revisor=MODELO_REVISOR, situacao="indisponivel", passos=passos)
    if cliente is None and not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        return indisponivel
    try:
        cliente = cliente or anthropic.Anthropic(timeout=30.0, max_retries=1)
        resposta = ferramentas.investigar(lambda m, sem: _chamar(cliente, m, sem), mensagens, fontes,
                                          passos, [], MAX_FERRAMENTAS)
    except anthropic.AnthropicError as e:
        print("revisão indisponível:", repr(e))
        return indisponivel
    if resposta is None: return indisponivel
    texto = next((b.text for b in resposta.content if b.type == "text"), "")
    try:
        dados = json.loads(texto)
        return Revisao(modelo_revisor=resposta.model, situacao="ok", concorda=bool(dados["concorda"]),
                       forca=min(1.0, max(0.0, float(dados["forca"]))), argumento=str(dados["argumento"]), passos=passos)
    except (json.JSONDecodeError, KeyError, TypeError, ValueError, ValidationError):
        return indisponivel


def aplicar(parecer: Parecer, revisao: Revisao) -> None:
    """Discordância forte do revisor: a decisão vai para o humano com prioridade."""
    if revisao.situacao == "ok" and revisao.concorda is False and (revisao.forca or 0) >= FORCA_PARA_CHAMAR_HUMANO:
        parecer.precisa_olho_humano = True
