"""Ferramentas que o agente de triagem pode chamar.

O agente nunca lê o GPS bruto: cada ferramenta devolve um JSON pequeno sobre o alerta.
Quem implementa `Fontes` (replay, previsor, banco) garante a regra do instante: só o que
existe no horário simulado da triagem.
"""
import json
from typing import Protocol


class Fontes(Protocol):
    def ver_evento(self, id_evento: str) -> dict: ...
    def passagens_no_ponto(self, stop_id: str, servico: str, minutos: int) -> dict: ...
    def proximas_chegadas(self, stop_id: str, servico: str) -> dict: ...
    def vizinhos_da_linha(self, servico: str) -> dict: ...
    def qualidade_gps(self, id_veiculo: str) -> dict: ...
    def planejado(self, servico: str) -> dict: ...
    def decisoes_parecidas(self, tipo: str, servico: str) -> dict: ...


def _ferramenta(nome: str, descricao: str, **campos: dict) -> dict:
    return {
        "name": nome,
        "description": descricao,
        "strict": True,
        "input_schema": {"type": "object", "properties": campos,
                         "required": list(campos), "additionalProperties": False},
    }


TEXTO = {"type": "string"}
FERRAMENTAS = [
    _ferramenta("ver_evento", "Detalhes do evento: tipo, linha, ponto, veículo, evidência e confiança do detector.",
                id_evento=TEXTO),
    _ferramenta("passagens_no_ponto",
                "Passagens observadas da linha no ponto nos últimos N minutos, com intervalos e a mediana.",
                stop_id=TEXTO, servico=TEXTO, minutos={"type": "integer"}),
    _ferramenta("proximas_chegadas",
                "Previsão (Nível 1) dos próximos ônibus da linha no ponto, em minutos a partir de agora.",
                stop_id=TEXTO, servico=TEXTO),
    _ferramenta("vizinhos_da_linha",
                "Outros veículos da mesma linha: idade do último GPS e se estão no traçado.",
                servico=TEXTO),
    _ferramenta("qualidade_gps",
                "Qualidade do GPS de um veículo: segundos desde o último registro, % fora do traçado, relógio corrigido.",
                id_veiculo=TEXTO),
    _ferramenta("planejado", "Intervalo planejado da linha agora, pelo GTFS (sábado).", servico=TEXTO),
    _ferramenta("decisoes_parecidas",
                "Decisões humanas anteriores em eventos do mesmo tipo e linha (sem nome do operador).",
                tipo=TEXTO, servico=TEXTO),
]
NOMES = {f["name"] for f in FERRAMENTAS}


def executar(fontes: Fontes, nome: str, entrada: dict) -> dict:
    """Chama a ferramenta pelo nome. Erro vira resultado para o agente, não exceção."""
    if nome not in NOMES:
        return {"erro": f"ferramenta desconhecida: {nome}"}
    try:
        return getattr(fontes, nome)(**entrada)
    except (KeyError, ValueError, TypeError, LookupError) as e:
        return {"erro": f"{type(e).__name__}: {e}"}


def resumir(saida: dict, limite: int = 300) -> str:
    texto = json.dumps(saida, ensure_ascii=False)
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"
