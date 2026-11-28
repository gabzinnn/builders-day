"""Agenda: quando sair, janela da rotina, marcos do aviso por e-mail e o teste de envio."""
from types import SimpleNamespace as NS

from app import agenda
from app.agenda import Avisos, marco_da_vez, na_janela, quando_sair
from app.conta import Contas

T = 1767447000.0   # 2026-01-03T13:30:00Z = 10:30 no Rio, sábado
ROTINA = {"nome": "Trabalho", "origem": {"stop_id": "P1", "nome": "Praça Seca"}, "destino": {"stop_id": "P9", "nome": "Centro"},
          "linha": "371", "dias": ["sab"], "hora": "10:45", "minutos_ate_o_ponto": 5, "avisar": True, "avisos_min": [5, 3]}


def previsor(minutos):
    return NS(proximos=lambda sid, t: [(T + m * 60, f"SA-{m}", "371") for m in minutos])


def test_pula_o_onibus_que_nao_da_para_pegar():
    info = quando_sair(previsor([3, 12]), ROTINA, T, {})
    assert info["proximo"]["chega_em_min"] == 12 and info["sair_em_min"] == 6 and "Saia em 6 minutos" in info["frase"]
    sem = quando_sair(previsor([3]), ROTINA, T, {})
    assert sem["sair_em_min"] is None and "não pega a tempo" in sem["frase"]


def test_janela_e_dia():
    assert na_janela(ROTINA, T)                                        # 10:30, rotina das 10:45
    assert not na_janela({**ROTINA, "hora": "12:00"}, T)
    assert not na_janela({**ROTINA, "dias": ["seg"]}, T)


def test_marcos():
    assert marco_da_vez(7, [5, 3], set()) is None
    assert marco_da_vez(4, [5, 3], set()) == 5
    assert marco_da_vez(2, [5, 3], {5}) == 3
    assert marco_da_vez(2, [5, 3], {5, 3}) is None


def test_um_email_por_marco(tmp_path):
    contas = Contas(str(tmp_path / "c"))
    contas.salvar("u-1", consentido_em="x", rotinas=[ROTINA])
    contas.email = lambda uid: "pessoa@exemplo.com"
    enviados = []
    relogio = NS(agora=lambda: T)
    av = Avisos(contas, previsor([10]), relogio, enviar=lambda para, assunto, texto: enviados.append(assunto))
    assert av.rodada(T) == 1 and "Saia em 4 min" in enviados[0]    # 10 min - 5 de caminhada - 1 de folga
    assert av.rodada(T) == 0                                          # o mesmo marco não repete
    av.p = previsor([8]); assert av.rodada(T) == 1 and "Saia em 2 min" in enviados[1]
    contas.salvar("u-1", rotinas=[{**ROTINA, "avisar": False}])
    av.enviados.clear(); assert av.rodada(T) == 0                     # aviso desligado: nada sai


def test_sem_chave_nao_envia(monkeypatch):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    assert not agenda.email_configurado()
    try: agenda.enviar_email("a@b.c", "x", "y"); assert False
    except RuntimeError as e: assert "não configurado" in str(e)
