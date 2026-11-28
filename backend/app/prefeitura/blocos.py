"""Blocos da resposta do chat "Pergunte aos dados" (Área da Prefeitura).

O modelo nunca gera HTML: a resposta é uma lista de blocos com schema fechado, validada aqui antes de sair.
A tela tem um componente por tipo de bloco. Números vêm das consultas (app/prefeitura/dados.py), nunca do modelo.
"""
from typing import Annotated, Literal

from pydantic import BaseModel, Field

Celula = str | float | int | None


class Texto(BaseModel):
    tipo: Literal["texto"] = "texto"
    texto: str = Field(max_length=4000)
    formato: Literal["normal", "boletim"] = "normal"


class Numero(BaseModel):
    tipo: Literal["numero"] = "numero"
    rotulo: str = Field(max_length=120)
    valor: float | None                       # None = sem dado (a tela explica)
    unidade: str = Field(default="", max_length=20)
    chave: str = Field(max_length=60)         # nome do fato: a verificação recalcula por este nome
    verificado: bool = False
    variacao_pct: float | None = None


class Ponto(BaseModel):
    rotulo: str = Field(max_length=80)
    valor: float | None


class Serie(BaseModel):
    nome: str = Field(max_length=80)
    pontos: list[Ponto] = Field(max_length=200)


class Grafico(BaseModel):
    tipo: Literal["grafico"] = "grafico"
    titulo: str = Field(max_length=120)
    forma: Literal["barras", "linhas"]
    unidade: str = Field(default="", max_length=20)
    series: list[Serie] = Field(max_length=6)
    alt: str = Field(max_length=600)          # texto alternativo para quem não vê o gráfico


class Tabela(BaseModel):
    tipo: Literal["tabela"] = "tabela"
    titulo: str = Field(max_length=120)
    colunas: list[str] = Field(max_length=10)
    linhas: list[list[Celula]] = Field(max_length=100)


class Marcador(BaseModel):
    lat: float = Field(ge=-23.2, le=-22.6)    # dentro do município do Rio
    lng: float = Field(ge=-43.9, le=-43.0)
    rotulo: str = Field(max_length=160)
    peso: float = 1


class Mapa(BaseModel):
    tipo: Literal["mapa"] = "mapa"
    titulo: str = Field(max_length=120)
    marcadores: list[Marcador] = Field(max_length=300)
    alt: str = Field(max_length=600)


class Fonte(BaseModel):
    nome: str = Field(max_length=120)
    detalhe: str = Field(default="", max_length=300)


class Fontes(BaseModel):
    tipo: Literal["fontes"] = "fontes"
    itens: list[Fonte] = Field(max_length=20)


class Acao(BaseModel):
    tipo: Literal["acao"] = "acao"
    rotulo: str = Field(max_length=80)
    acao: Literal["abrir_fila", "abrir_ocorrencias", "exportar_boletim"]   # só ações conhecidas, nunca URL do modelo
    alvo: str = Field(default="", max_length=60)


Bloco = Annotated[Texto | Numero | Grafico | Tabela | Mapa | Fontes | Acao, Field(discriminator="tipo")]


class Consulta(BaseModel):
    ferramenta: str
    parametros: dict
    resumo: str


class Resposta(BaseModel):
    id: str
    pergunta: str
    criado_em: str                     # relógio real, UTC
    modo: Literal["replay", "aovivo"]
    horario_dos_dados: str             # relógio dos dados (simulado no replay)
    conclusao: str
    blocos: list[Bloco]
    consultas: list[Consulta]          # "Como cheguei nisso"
    sugestoes: list[str] = Field(max_length=4)   # também serve de opções clicáveis quando o chat pergunta de volta
    verificado: bool                   # todos os números recalculados e iguais
    roteamento: str                    # "agente" (Claude pesquisou com ferramentas), "pronta", "modelo" (só escolheu a análise) ou "palavras"
    modelo_ia: str = ""                # modelo que respondeu (vem do provedor configurado, app/llm.py)
