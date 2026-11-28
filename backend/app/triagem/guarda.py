"""Autoconferência do texto do agente, feita em código.

Todo número do texto ao passageiro precisa vir do evento ou do retorno de alguma ferramenta.
Também confere o tamanho do texto falável (docs/acessibilidade.md).
"""
import datetime as dt
import json
import math
import re

LIMITE_TEXTO = 140
NUMERO = re.compile(r"\d+(?:[.,]\d+)?")
# Nas fontes, só número solto: dígitos dentro de código ("SA-00412", "4124O00003C0") não autorizam nada.
NUMERO_SOLTO = re.compile(r"(?<![\w-])\d+(?:[.,]\d+)?(?![\w-])")
ISO_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
RIO = dt.timezone(dt.timedelta(hours=-3))
SEMPRE_PERMITIDOS = {0.0, 1.0}   # "1 ônibus", "0 minutos" não precisam de fonte


def _numeros(texto: str, padrao=NUMERO) -> list[float]:
    return [float(n.replace(",", ".")) for n in padrao.findall(texto)]


def numeros_das_fontes(fontes: list) -> set[float]:
    """Números que o agente pode citar: os das fontes, arredondados, e as horas UTC já na hora do Rio."""
    texto = json.dumps(fontes, ensure_ascii=False)
    aceitos = set(SEMPRE_PERMITIDOS)
    # Data ISO não vale como fonte de número ("2026-01-03" não autoriza "3 minutos"); só a hora do Rio.
    for n in _numeros(ISO_UTC.sub(" ", texto), NUMERO_SOLTO):
        aceitos |= {n, float(round(n)), float(math.floor(n)), float(math.ceil(n))}
    for iso in ISO_UTC.findall(texto):
        rio = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(RIO)
        aceitos |= {float(rio.hour), float(rio.minute)}
    return aceitos


def conferir(texto: str, fontes: list, limite: int = LIMITE_TEXTO) -> list[str]:
    """Lista de problemas do texto. Vazia quando o texto passa."""
    problemas = []
    if len(texto) > limite:
        problemas.append(f"texto com {len(texto)} caracteres; o limite é {limite}")
    aceitos = numeros_das_fontes(fontes)
    sem_fonte = sorted({n for n in _numeros(texto) if n not in aceitos})
    for n in sem_fonte:
        problemas.append(f"o número {n:g} não aparece no evento nem nas ferramentas")
    return problemas
