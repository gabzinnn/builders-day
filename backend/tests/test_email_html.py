"""E-mail de aviso em HTML: renderiza com dados de exemplo, escapa valores dinâmicos, tem o botão e vai junto do texto simples."""
from app import agenda
from app.agenda import RODAPE, cartao_do_email
from app.email_html import CONTA, SITE, renderizar

INFO = {"sair_em_min": 4, "sair_as": "10:34", "problemas": [], "frase": "Trabalho: A 371 chega no ponto Praça Seca às 10:40.",
        "proximo": {"servico": "371", "chegada": "10:40", "chega_em_min": 10}}
ROTINA = {"nome": "Trabalho", "origem": {"nome": "Praça Seca"}, "linha": "371"}


def test_renderiza_cartao_botao_e_rodape():
    html = renderizar("Saia em 4 min: 371 no ponto Praça Seca", INFO["frase"], cartao_do_email(INFO, ROTINA), RODAPE)
    assert html.startswith("<!doctype html>") and "max-width:600px" in html
    assert "Saia em 4 min" in html and "371" in html and "10:40" in html and "10:34" in html and "Praça Seca" in html
    assert f'href="{SITE}"' in html and "Abrir no No Ponto" in html and f'href="{CONTA}"' in html
    assert "Builders Day Rio" in html and "não é serviço oficial da Prefeitura" in html


def test_escapa_html_dos_valores_dinamicos():
    rot = {**ROTINA, "origem": {"nome": '<script>alert(1)</script>'}}
    html = renderizar('Rotina <b>"x"</b>', "- item <img src=x onerror=1>", cartao_do_email(INFO, rot))
    assert "<script>" not in html and "<img" not in html and "<b>" not in html
    assert "&lt;script&gt;" in html and "&lt;img src=x onerror=1&gt;" in html


def test_sem_rastreio_nem_imagem_nem_estilo_externo():
    html = renderizar("x", "y", None, RODAPE)
    assert "<img" not in html and "<link" not in html and "<script" not in html and "utm_" not in html


def test_lista_vira_ul_e_cartao_de_problema_tem_tom_de_atencao():
    info = {**INFO, "problemas": ["Ônibus atrasados"]}
    c = cartao_do_email(info, ROTINA)
    assert c["tom"] == "atencao" and c["titulo"].startswith("Pode haver problema")
    html = renderizar("Atenção", "Pode haver problema:\n- Ônibus atrasados", c)
    assert "<ul" in html and "<li" in html and "Ônibus atrasados" in html and "#FFF0CC" in html


def test_sem_onibus_o_cartao_nao_inventa_horario():
    c = cartao_do_email({"sair_em_min": None, "problemas": [], "proximo": None}, ROTINA)
    assert c["chegada"] is None and c["sair_as"] is None and c["linha"] == "371"


def test_brevo_e_resend_mandam_html_e_texto_simples(monkeypatch):
    enviados = []
    monkeypatch.setattr(agenda, "_post", lambda url, corpo, cab: enviados.append(corpo))
    monkeypatch.setenv("EMAIL_PROVEDOR", "brevo"); monkeypatch.setenv("BREVO_API_KEY", "k"); monkeypatch.setenv("EMAIL_REMETENTE", "No Ponto <t@gmail.com>")
    agenda.enviar_email("a@b.c", "Saia em 4 min", INFO["frase"], cartao_do_email(INFO, ROTINA))
    monkeypatch.setenv("EMAIL_PROVEDOR", "resend"); monkeypatch.setenv("RESEND_API_KEY", "k")
    agenda.enviar_email("a@b.c", "Saia em 4 min", INFO["frase"])
    brevo, resend = enviados
    assert "Abrir no No Ponto" in brevo["htmlContent"] and brevo["textContent"].startswith("Trabalho:") and "<" not in brevo["textContent"]
    assert "Abrir no No Ponto" in resend["html"] and resend["text"].startswith("Trabalho:")
