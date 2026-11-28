"""Interpreta o motivo que o operador do ônibus escreve no modo caos (texto livre, curto) e monta o aviso
que vai ao passageiro: o problema, o motivo informado e quanto isso deve atrasar.

Regras simples por palavra-chave (sem IA): o texto do operador é repassado entre aspas, nunca reescrito,
e a categoria só organiza. Se nada bater, fica "ocorrência na operação"."""
import unicodedata

CATEGORIAS = [
    ("problema mecânico no ônibus", ("pneu", "quebr", "engui", "mecanic", "motor", "freio", "pane", "defeito", "superaquec", "bateria", "embreag", "porta")),
    ("acidente", ("acidente", "batida", "bateu", "colis", "atropel", "abalroa")),
    ("trânsito intenso", ("transito", "engarraf", "congestion", "lento", "retenc")),
    ("manifestação ou bloqueio da via", ("manifesta", "protesto", "bloque", "interdi", "obra", "evento")),
    ("chuva ou alagamento", ("chuva", "alaga", "enchente", "temporal", "queda de arvore", "arvore")),
    ("falta de motorista ou troca de turno", ("motorista", "turno", "escala", "rendi")),
    ("problema de segurança", ("assalto", "seguranc", "tiro", "operacao policial", "violenc", "confronto")),
    ("passageiro passando mal", ("passou mal", "passando mal", "socorro", "samu", "desmai")),
]


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def categoria(motivo: str) -> str:
    t = _sem_acento(motivo)
    for nome, chaves in CATEGORIAS:
        if any(k in t for k in chaves): return nome
    return "ocorrência na operação"


def impacto_min(intervalo_normal_s: float, buraco_vezes: float) -> int:
    """Espera a mais no ponto: o buraco previsto menos o intervalo normal da linha, em minutos (mínimo 1)."""
    return max(1, round((buraco_vezes - 1) * intervalo_normal_s / 60))


def aviso(servico: str, motivo: str, ponto: str, n_onibus: int, minutos: int) -> str:
    cat = categoria(motivo)
    retirados = f"{n_onibus} ônibus {'saiu' if n_onibus == 1 else 'saíram'} de circulação"
    return (f"Linha {servico}: {retirados} por {cat} (motivo informado pela operação: “{motivo.strip()}”). "
            f"Isso deve aumentar a espera perto de {ponto} em cerca de {minutos} min.")
