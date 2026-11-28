"""Formatos da triagem (Nível 3). Campos seguem docs/desafio/modelos-de-entrega/."""
from typing import Literal
from pydantic import BaseModel


class Evento(BaseModel):
    """Evento candidato vindo do detector (mesmas colunas de eventos.csv). Ids são texto."""
    id_evento: str
    detectado_em: str          # UTC, termina em Z
    tipo: str                  # buraco, comboio, atraso, desvio, viagem_nao_realizada
    servico: str
    id_veiculo: str = ""
    stop_id: str = ""
    descricao: str
    evidencia: str
    confianca: float           # do detector, 0 a 1
    modelo_detector: str


class Parecer(BaseModel):
    """O que o agente devolve no fim da investigação."""
    confianca_triagem: float
    recomendacao: Literal["avisar", "nao_avisar"]
    nivel_comunicacao: Literal["nenhum", "alerta_generico", "aviso_ativo"]
    texto_sugerido: str
    justificativa: str
    acao_operacional: Literal["segurar_veiculo", "verificar_veiculo", "nenhuma"]
    precisa_olho_humano: bool


class Passo(BaseModel):
    """Uma ferramenta chamada pelo agente. Vai para a tela "O que o agente investigou"."""
    ordem: int
    ferramenta: str
    entrada: dict
    resumo_saida: str
    erro: bool = False


class Revisao(BaseModel):
    """Parecer do revisor: outro modelo tenta derrubar a recomendação da triagem com evidência."""
    modelo_revisor: str
    situacao: Literal["ok", "indisponivel"]
    concorda: bool | None = None
    forca: float | None = None         # 0 a 1: quanto a evidência contra pesa
    argumento: str = ""
    passos: list[Passo] = []


class Triagem(BaseModel):
    id_evento: str
    avaliado_em: str           # UTC, termina em Z
    modelo_triagem: str        # modelo que de fato respondeu
    situacao: Literal["ok", "texto_reprovado", "indisponivel"]
    parecer: Parecer | None    # None quando a IA não respondeu
    passos: list[Passo]
    problemas_guarda: list[str] = []
    revisao: Revisao | None = None
    motivo: str = ""          # por que a IA não deu parecer (aparece para a operadora e ajuda a diagnosticar)


# Schema da resposta final (structured outputs). Limites numéricos são conferidos depois, em código.
SCHEMA_PARECER = {
    "type": "object",
    "properties": {
        "confianca_triagem": {"type": "number"},
        "recomendacao": {"type": "string", "enum": ["avisar", "nao_avisar"]},
        "nivel_comunicacao": {"type": "string", "enum": ["nenhum", "alerta_generico", "aviso_ativo"]},
        "texto_sugerido": {"type": "string"},
        "justificativa": {"type": "string"},
        "acao_operacional": {"type": "string", "enum": ["segurar_veiculo", "verificar_veiculo", "nenhuma"]},
        "precisa_olho_humano": {"type": "boolean"},
    },
    "required": ["confianca_triagem", "recomendacao", "nivel_comunicacao", "texto_sugerido",
                 "justificativa", "acao_operacional", "precisa_olho_humano"],
    "additionalProperties": False,
}

SCHEMA_REVISAO = {
    "type": "object",
    "properties": {
        "concorda": {"type": "boolean"},
        "forca": {"type": "number"},
        "argumento": {"type": "string"},
    },
    "required": ["concorda", "forca", "argumento"],
    "additionalProperties": False,
}
