"""Corpo em HTML do e-mail de aviso, na identidade visual do No Ponto (frontend/identidade/tokens.json).

Regras de e-mail (o que funciona no Gmail, no Outlook e no celular):
- uma coluna de até 600 px, feita com <table>, e todo estilo inline (muitos leitores apagam o <style>);
- sem fonte web, sem SVG, sem imagem e sem anexo: a marca é texto estilizado e a fonte tem fallback (Arial);
- sem pixel de rastreio nem link com parâmetro de rastreio (LGPD).

Segurança: TODO valor dinâmico (nome da rotina, ponto, linha, frases) passa por html.escape antes de entrar no HTML.
O texto simples continua indo junto (multipart): quem não abre HTML lê o mesmo conteúdo.
"""
from html import escape

SITE = "https://builders-day.onrender.com"
CONTA = f"{SITE}/conta"

# cores de frontend/identidade/tokens.json
AZUL_RIO, AZUL_NOITE, AZUL_CEU, AZUL_CLARO = "#0A75C9", "#0B3558", "#4FBDF0", "#E2F3FD"
VERMELHO, NEVOA, LINHA, CINZA = "#D7192F", "#F4F9FD", "#D3E3F0", "#4A6278"
TONS = {"ok": ("#137347", "#E3F3EA"), "atencao": ("#8A5300", "#FFF0CC")}   # (texto, fundo)
FONTE = "'Public Sans', Arial, Helvetica, sans-serif"
FONTE_DADOS = "'IBM Plex Mono', Menlo, Consolas, 'Courier New', monospace"


def _paragrafos(texto: str) -> str:
    """Texto simples -> HTML: linha em branco separa parágrafos, linhas com '- ' viram lista. Tudo escapado."""
    partes = []
    for bloco in [b for b in texto.strip().split("\n\n") if b.strip()]:
        linhas = [l.rstrip() for l in bloco.split("\n") if l.strip()]
        itens = [l[2:] for l in linhas if l.startswith("- ")]
        soltas = [l for l in linhas if not l.startswith("- ")]
        if soltas:
            partes.append(f'<p style="margin:0 0 12px;font-size:16px;line-height:24px;color:{AZUL_NOITE};">'
                          + "<br>".join(escape(l) for l in soltas) + "</p>")
        if itens:
            lis = "".join(f'<li style="margin:0 0 8px;">{escape(i)}</li>' for i in itens)
            partes.append(f'<ul style="margin:0 0 12px;padding:0 0 0 20px;font-size:16px;line-height:24px;color:{AZUL_NOITE};">{lis}</ul>')
    return "".join(partes)


def _dado(rotulo: str, valor: str) -> str:
    return (f'<td valign="top" width="33%" style="padding:0 8px 0 0;">'
            f'<div style="font-family:{FONTE};font-size:12px;line-height:16px;color:{CINZA};text-transform:uppercase;letter-spacing:1px;">{escape(rotulo)}</div>'
            f'<div style="font-family:{FONTE_DADOS};font-size:22px;line-height:30px;font-weight:bold;color:{AZUL_NOITE};">{escape(valor)}</div></td>')


def _cartao(c: dict) -> str:
    """Faixa colorida com o título e, se houver, a linha, o horário previsto e a hora de sair, e o ponto."""
    cor, fundo = TONS.get(c.get("tom"), TONS["ok"])
    dados = [(r, c[k]) for r, k in (("Linha", "linha"), ("Chega às", "chegada"), ("Saia às", "sair_as")) if c.get(k)]
    grade = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:16px 0 0;"><tr>'
             + "".join(_dado(r, v) for r, v in dados) + "</tr></table>") if dados else ""
    ponto = (f'<p style="margin:12px 0 0;font-family:{FONTE};font-size:15px;line-height:22px;color:{CINZA};">'
             f'Ponto: <strong style="color:{AZUL_NOITE};">{escape(c["ponto"])}</strong></p>') if c.get("ponto") else ""
    return (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="background:{fundo};border-left:6px solid {cor};border-radius:8px;margin:0 0 20px;"><tr>'
            f'<td style="padding:16px 20px;font-family:{FONTE};">'
            f'<div style="font-size:20px;line-height:28px;font-weight:bold;color:{cor};">{escape(c["titulo"])}</div>'
            f"{grade}{ponto}</td></tr></table>")


def renderizar(assunto: str, texto: str, cartao: dict | None = None, rodape: str = "") -> str:
    """Monta o e-mail inteiro em HTML. `texto` é o mesmo do texto simples (sem o rodapé)."""
    corpo = (_cartao(cartao) if cartao else "") + _paragrafos(texto)
    marca = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
             f'<td valign="middle" style="width:14px;"><div style="width:14px;height:14px;background:{VERMELHO};border-radius:7px;font-size:0;line-height:0;">&nbsp;</div></td>'
             f'<td style="padding:0 0 0 10px;font-family:{FONTE};font-size:26px;line-height:30px;font-weight:bold;color:#FFFFFF;letter-spacing:-0.5px;">No Ponto</td>'
             f"</tr></table>"
             f'<div style="font-family:{FONTE};font-size:13px;line-height:18px;color:{AZUL_CLARO};padding:6px 0 0;">Seu ônibus, na hora certa.</div>')
    botao = (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0 4px;"><tr>'
             f'<td align="center" bgcolor="{AZUL_RIO}" style="border-radius:8px;">'
             f'<a href="{SITE}" target="_blank" style="display:inline-block;padding:14px 28px;font-family:{FONTE};font-size:16px;'
             f'font-weight:bold;line-height:20px;color:#FFFFFF;text-decoration:none;border-radius:8px;">Abrir no No Ponto</a>'
             f"</td></tr></table>")
    nota = escape(rodape.strip().lstrip("—").strip())
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{escape(assunto)}</title></head>
<body style="margin:0;padding:0;background:{NEVOA};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{escape(assunto)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{NEVOA};"><tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px;background:#FFFFFF;border:1px solid {LINHA};border-radius:12px;">
<tr><td style="background:{AZUL_NOITE};padding:22px 28px;border-radius:12px 12px 0 0;border-bottom:4px solid {AZUL_CEU};">{marca}</td></tr>
<tr><td style="padding:28px 28px 8px;font-family:{FONTE};">
<h1 style="margin:0 0 18px;font-family:{FONTE};font-size:22px;line-height:30px;color:{AZUL_NOITE};">{escape(assunto)}</h1>
{corpo}{botao}</td></tr>
<tr><td style="padding:20px 28px 24px;border-top:1px solid {LINHA};font-family:{FONTE};font-size:12px;line-height:18px;color:{CINZA};">
{nota}<br><a href="{CONTA}" target="_blank" style="color:{AZUL_RIO};text-decoration:underline;">Gerenciar ou desligar os avisos na sua conta</a>
</td></tr></table></td></tr></table></body></html>"""
