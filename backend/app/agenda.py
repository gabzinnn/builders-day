"""Agenda do passageiro: quando sair de casa para pegar o ônibus da rotina, e o aviso por e-mail.

É um algoritmo, não um agente: usa a previsão do Nível 1 no ponto de origem da rotina e desconta a caminhada até o
ponto e 1 min de folga. Não há IA aqui: o horário vem da previsão, e a frase é montada com os números dela.

Avisos por e-mail (docs/seguranca-lgpd.md):
- só para rotina com `avisar` ligado, num dia marcado, perto da hora planejada (de 40 min antes a 10 min depois);
- um e-mail por marco ("saia em 5 min", "saia em 3 min"...), uma vez por dia; o e-mail da pessoa é lido do Supabase Auth
  na hora de enviar e não é guardado na nossa tabela;
- só no modo ao vivo (horário real). O replay é um sábado gravado com horário simulado: não manda e-mail de verdade.
- envio pelo Resend (padrão, RESEND_API_KEY) ou pelo Brevo (EMAIL_PROVEDOR=brevo, BREVO_API_KEY), com EMAIL_REMETENTE.
  Sem a chave do provedor escolhido, os avisos ficam desligados e a tela diz isso. No log, o e-mail vai mascarado.
"""
import datetime as dt
import json
import os
import threading
import time
import urllib.error
import urllib.request

from app.email_html import CONTA, renderizar

DIA = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
RIO = dt.timezone(dt.timedelta(hours=-3))
FOLGA_S = 60                   # chegar ao ponto 1 min antes do ônibus
JANELA_ANTES_MIN = 40          # começa a olhar a rotina 40 min antes da hora planejada
JANELA_DEPOIS_MIN = 10         # e para 10 min depois
MARCOS_PADRAO = [5, 3]
ATRASO_LIMITE_MIN = 8          # o ônibus que dá para pegar passa 8 min ou mais depois do horário da rotina: é problema
JANELA_PREVISAO_MIN = 25       # a previsão vai até ~30 min: antes disso, "nenhum ônibus" não quer dizer nada
EVENTOS_PROBLEMA = {"buraco": "intervalo maior que o normal", "atraso": "ônibus atrasados", "desvio": "ônibus fora do itinerário",
                    "viagem_nao_realizada": "viagem que não saiu"}


def hora_rio(t: float) -> str: return dt.datetime.fromtimestamp(t, RIO).strftime("%H:%M")


def chegadas_da_rotina(p, r: dict, T: float, coords_cache: dict) -> list[tuple[float, str]]:
    """Próximos ônibus no ponto de origem: da linha escolhida, ou de qualquer linha direta até o destino."""
    from app.previsao.rotas import indice, planejar
    origem, destino = r["origem"]["stop_id"], r["destino"]["stop_id"]
    if r.get("linha"):
        return sorted((t, serv) for t, _v, serv in p.proximos(origem, T) if serv == r["linha"])
    if "coords" not in coords_cache: coords_cache["coords"] = indice(p)["coords"]
    coords = coords_cache["coords"]
    if origem not in coords or destino not in coords: return []
    rotas = planejar(p, coords[origem], coords[destino], T, limite=3)
    return sorted((T + rt["onibus"][0]["minutos_ate_embarque"] * 60, rt["servico"]) for rt in rotas
                  if not rt["onibus"][0].get("estimado"))   # o aviso de sair só com ônibus real a caminho


def quando_sair(p, r: dict, T: float, coords_cache: dict) -> dict:
    """Para uma rotina: o primeiro ônibus que dá para pegar, em quantos minutos sair e a frase para ler em voz alta."""
    hoje = DIA[dt.datetime.fromtimestamp(T, RIO).weekday()]
    item = {"nome": r["nome"], "hoje": hoje in r["dias"], "hora_planejada": r["hora"], "origem": r["origem"]["nome"]}
    if r.get("baldeacao") and r.get("linha"):
        com_troca = quando_sair_com_troca(p, r, T, item)
        if com_troca: return com_troca
    chegadas = chegadas_da_rotina(p, r, T, coords_cache)
    caminhada = r.get("minutos_ate_o_ponto", 5) * 60 + FOLGA_S
    pegaveis = [(t, s) for t, s in chegadas if t - T - caminhada >= 0]
    if not chegadas:
        return item | {"proximo": None, "sair_em_min": None, "frase": f"{r['nome']}: nenhum ônibus previsto agora no ponto {r['origem']['nome']}."}
    perdido = next(((t, s) for t, s in chegadas if t - T - caminhada < 0), None)   # o que chega antes de dar tempo
    if not pegaveis:
        t, serv = chegadas[0]
        return item | {"proximo": None, "sair_em_min": None,
                       "frase": f"{r['nome']}: a {serv} chega em cerca de {round((t - T) / 60)} minutos, mas não dá tempo de chegar ao ponto {r['origem']['nome']}. Nenhum outro previsto agora."}
    t, serv = pegaveis[0]
    sair = max(0, int((t - T - caminhada) // 60))   # arredonda para baixo: melhor sair um pouco antes
    chega = round((t - T) / 60)
    antes = f"A {perdido[1]} que chega em {round((perdido[0] - T) / 60)} minutos você não pega. " if perdido and perdido[0] < t else ""
    frase = (f"{r['nome']}: {antes}A {serv} chega no ponto {r['origem']['nome']} às {hora_rio(t)}, em cerca de {chega} minutos. "
             + (f"Saia em {sair} minutos, às {hora_rio(T + sair * 60)}." if sair > 0 else "Saia agora."))
    return item | {"proximo": {"servico": serv, "chega_em_min": chega, "chegada": hora_rio(t), "chegada_ts": t}, "sair_em_min": sair, "sair_as": hora_rio(T + sair * 60),
                   "frase": frase, "depois": [{"servico": s, "chega_em_min": round((x - T) / 60)} for x, s in pegaveis[1:3]]}


FOLGA_TROCA_S = 180            # chegar ao ponto da troca 3 min antes do segundo ônibus (margem de segurança)
HORIZONTE_TROCA_S = 3600       # o segundo ônibus pode estar longe: olha até 1 h à frente


def quando_sair_com_troca(p, r: dict, T: float, item: dict) -> dict | None:
    """Rotina com baldeação: parte do SEGUNDO ônibus e volta. Para o primeiro segundo ônibus que dá para pegar, escolhe
    o primeiro ônibus MAIS TARDE que ainda chega à troca com FOLGA_TROCA_S de folga. Assim a pessoa sai o mais tarde
    possível e não fica esperando à toa no ponto da troca. None = sem o segundo ônibus na previsão (cai no cálculo simples)."""
    b = r["baldeacao"]
    caminhada = r.get("minutos_ate_o_ponto", 5) * 60 + FOLGA_S
    troca_s = b.get("minutos_troca", 0) * 60
    primeiros = []   # (sai do ponto de casa, chega no ponto onde desce para trocar, linha)
    for t, v, serv in p.proximos(r["origem"]["stop_id"], T, HORIZONTE_TROCA_S):
        if serv != r["linha"] or t - T - caminhada < 0: continue
        fim = p.preve(v, r["destino"]["stop_id"], T)
        if fim is not None and fim > t: primeiros.append((t, fim, serv))
    segundos = sorted((t, serv) for t, _v, serv in p.proximos(b["embarque"]["stop_id"], T, HORIZONTE_TROCA_S) if serv == b["linha"])
    if not primeiros or not segundos: return None
    for t2, serv2 in segundos:
        da = [x for x in primeiros if x[1] + troca_s + FOLGA_TROCA_S <= t2]
        if not da: continue
        t1, fim1, serv1 = max(da, key=lambda x: x[0])            # o mais tarde que ainda faz a troca
        cedo = min(da, key=lambda x: x[0])                        # o primeiro que daria para pegar
        sair = max(0, int((t1 - T - caminhada) // 60))
        espera = round((t2 - fim1 - troca_s) / 60)
        ganho = round((t1 - cedo[0]) / 60)
        frase = (f"{r['nome']}: o {serv2} passa em {b['embarque']['nome']} às {hora_rio(t2)}. Pegue o {serv1} das {hora_rio(t1)} em {r['origem']['nome']}: "
                 f"ele chega à troca às {hora_rio(fim1)}, com {espera} min de folga. "
                 + (f"Saia em {sair} minutos, às {hora_rio(T + sair * 60)}." if sair > 0 else "Saia agora.")
                 + (f" Não adianta sair antes: o {cedo[2]} das {hora_rio(cedo[0])} só te deixaria esperando mais {ganho} min na troca." if ganho >= 2 else ""))
        return item | {"proximo": {"servico": serv1, "chega_em_min": round((t1 - T) / 60), "chegada": hora_rio(t1), "chegada_ts": t1},
                       "sair_em_min": sair, "sair_as": hora_rio(T + sair * 60), "frase": frase, "depois": [],
                       "troca": {"servico": serv2, "ponto": b["embarque"]["nome"], "chegada": hora_rio(t2), "chega_na_troca": hora_rio(fim1),
                                 "folga_min": espera, "sairia_antes_min": ganho if ganho >= 2 else 0}}
    t2, serv2 = segundos[-1]
    return item | {"proximo": None, "sair_em_min": None, "depois": [],
                   "frase": f"{r['nome']}: nenhum {r['linha']} chega a tempo de pegar o {serv2} em {b['embarque']['nome']} na próxima hora."}


def _planejada(r: dict, T: float) -> float:
    agora = dt.datetime.fromtimestamp(T, RIO)
    h, m = map(int, r["hora"].split(":"))
    return agora.replace(hour=h, minute=m, second=0, microsecond=0).timestamp()


def problemas(info: dict, r: dict, T: float, registro=None) -> list[str]:
    """O que pode atrapalhar a rotina hoje, em frases curtas. Vazio = tudo certo."""
    achados = []
    if not info["hoje"]: return achados
    planejada = _planejada(r, T)
    linha = r.get("linha") or (info.get("proximo") or {}).get("servico")
    if planejada - JANELA_PREVISAO_MIN * 60 <= T <= planejada + 10 * 60:
        prox = info.get("proximo")
        if info["sair_em_min"] is None:
            achados.append(f"Nenhum ônibus{' da ' + linha if linha else ''} dá para pegar agora no ponto {r['origem']['nome']}.")
        elif prox and prox.get("chegada_ts") and prox["chegada_ts"] - planejada >= ATRASO_LIMITE_MIN * 60:
            atraso = round((prox["chegada_ts"] - planejada) / 60)
            achados.append(f"O próximo ônibus da {prox['servico']} só passa às {prox['chegada']}, {atraso} min depois do seu horário ({r['hora']}).")
    if registro is not None and linha:
        vistos = set()
        for e in list(registro.eventos.values()):
            if e.get("servico") != linha or e.get("caos") or e.get("tipo") not in EVENTOS_PROBLEMA: continue
            try: t = dt.datetime.fromisoformat(e["detectado_em"].replace("Z", "+00:00")).timestamp()
            except (KeyError, ValueError): continue
            if T - 3600 <= t <= T and e["tipo"] not in vistos:
                vistos.add(e["tipo"])
                achados.append(f"A operação detectou {EVENTOS_PROBLEMA[e['tipo']]} na linha {linha} às {hora_rio(t)}.")
        for d in list(registro.decisoes.values()):
            ev = registro.eventos.get(d.get("id_evento"), {})
            if ev.get("servico") == linha and d.get("decisao_humana") in ("aceitou", "ajustou") and d.get("texto_final") and d["texto_final"] not in achados:
                try: t = dt.datetime.fromisoformat(d["decidido_em"].replace("Z", "+00:00")).timestamp()
                except (KeyError, ValueError): continue
                if T - 3600 <= t <= T: achados.append(f"Aviso da operação: {d['texto_final']}")
    return achados[:4]


def alternativas(p, r: dict, T: float, coords_cache: dict, limite: int = 3) -> list[dict]:
    """Outras rotas do ponto de origem ao de destino, sem a linha da rotina (diretas ou com uma troca)."""
    from app.previsao.planejador import planejar_rotas
    from app.previsao.rotas import indice
    if "coords" not in coords_cache: coords_cache["coords"] = indice(p)["coords"]
    coords = coords_cache["coords"]
    o, d = coords.get(r["origem"]["stop_id"]), coords.get(r["destino"]["stop_id"])
    if not o or not d: return []
    try: rotas = planejar_rotas(p, tuple(o), tuple(d), T, limite=limite + 3, max_trocas=1)
    except Exception as e:
        print("agenda: alternativas falharam:", repr(e)[:200]); return []
    saida = []
    for rota in rotas:
        linhas = [x["servico"] for x in rota.get("pernas") or [rota]]
        if r.get("linha") and r["linha"] in linhas: continue
        bus = rota["onibus"][0]
        saida.append({"linhas": linhas, "embarque": rota["embarque"]["nome"], "metros_ate_embarque": rota["embarque"]["metros"],
                      "onibus_em_min": round(bus["minutos_ate_embarque"]), "minutos_total": round(rota["minutos_total"]),
                      "chega_as": hora_rio(T + rota["minutos_total"] * 60), "trocas": len(linhas) - 1})
        if len(saida) >= limite: break
    return saida


def analisar(p, r: dict, T: float, coords_cache: dict, registro=None) -> dict:
    """quando_sair + o que pode dar errado + rotas alternativas (só quando há problema: o planejador custa)."""
    info = quando_sair(p, r, T, coords_cache)
    info["problemas"] = problemas(info, r, T, registro)
    info["alternativas"] = alternativas(p, r, T, coords_cache) if info["problemas"] else []
    if info.get("proximo"): info["proximo"].pop("chegada_ts", None)
    return info


def texto_do_problema(info: dict, r: dict) -> tuple[str, str]:
    linhas = ["Pode haver problema no seu trajeto de hoje:", *[f"- {x}" for x in info["problemas"]]]
    if info["alternativas"]:
        linhas += ["", "Outras opções agora:"]
        for a in info["alternativas"]:
            linhas.append(f"- {' e depois '.join(a['linhas'])}: embarque em {a['embarque']} ({a['metros_ate_embarque']} m a pé), ônibus em {a['onibus_em_min']} min, "
                          f"chega por volta das {a['chega_as']} ({a['minutos_total']} min porta a porta).")
    linhas += ["", info["frase"]]
    return f"Atenção na sua rotina: {r['nome']}", "\n".join(linhas)


def na_janela(r: dict, T: float) -> bool:
    """A rotina vale agora? Dia marcado e perto da hora planejada (no horário do Rio)."""
    agora = dt.datetime.fromtimestamp(T, RIO)
    if DIA[agora.weekday()] not in r["dias"]: return False
    h, m = map(int, r["hora"].split(":"))
    planejada = agora.replace(hour=h, minute=m, second=0, microsecond=0)
    return planejada - dt.timedelta(minutes=JANELA_ANTES_MIN) <= agora <= planejada + dt.timedelta(minutes=JANELA_DEPOIS_MIN)


def marco_da_vez(sair_em: int, marcos: list[int], enviados: set[int]) -> int | None:
    """O menor marco já alcançado que ainda não foi avisado (se pular de 6 para 2 min, manda só o de 3, não os dois)."""
    alcancados = [m for m in marcos if sair_em <= m]
    if not alcancados: return None
    m = min(alcancados)
    return None if m in enviados else m


# --- e-mail (Resend ou Brevo, escolhido por EMAIL_PROVEDOR) ---
RODAPE = ("\n\n—\nNo Ponto, protótipo do Desafio Rio feito no Builders Day Rio (não é serviço oficial da Prefeitura). "
          "Dados: SMTR, Prefeitura do Rio de Janeiro. Para parar os avisos, desligue na sua agenda ou apague a conta em "
          + CONTA + ".")
CHAVES = {"resend": "RESEND_API_KEY", "brevo": "BREVO_API_KEY"}


def provedor_email() -> str:
    """resend (padrão) ou brevo. Valor desconhecido cai no resend, para não quebrar o que já funcionava."""
    p = os.getenv("EMAIL_PROVEDOR", "resend").strip().lower()
    return p if p in CHAVES else "resend"


def email_configurado() -> bool: return bool(os.getenv(CHAVES[provedor_email()]))


def mascarar(email: str) -> str:
    """LGPD: no log vai só a primeira letra e o domínio (g***@gmail.com), nunca o endereço inteiro."""
    nome, _, dominio = email.partition("@")
    return f"{nome[:1]}***@{dominio}" if dominio else "***"


def separar_remetente(texto: str) -> tuple[str, str]:
    """'No Ponto <eu@gmail.com>' -> ('No Ponto', 'eu@gmail.com'). Só o e-mail também vale."""
    texto = texto.strip()
    if "<" in texto and texto.endswith(">"):
        nome, email = texto[:-1].split("<", 1)
        return nome.strip().strip('"') or "No Ponto", email.strip()
    return "No Ponto", texto


def _post(url: str, corpo: dict, cabecalhos: dict) -> None:
    """POST JSON com timeout de 10 s. Deixa HTTPError subir; rede fora vira RuntimeError com texto claro."""
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), method="POST",
                                 headers={**cabecalhos, "Content-Type": "application/json", "Accept": "application/json",
                                          "User-Agent": "no-ponto/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: r.read()
    except urllib.error.HTTPError: raise
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise RuntimeError("Não foi possível falar com o serviço de e-mail. Tente de novo em alguns minutos.") from e


def _enviar_brevo(chave: str, para: str, assunto: str, texto: str, html: str) -> None:
    remetente = os.getenv("EMAIL_REMETENTE", "").strip()
    if not remetente:
        raise RuntimeError("Falta EMAIL_REMETENTE no servidor (o e-mail verificado no Brevo, ex.: No Ponto <time@gmail.com>).")
    nome, email = separar_remetente(remetente)
    corpo = {"sender": {"name": nome, "email": email}, "to": [{"email": para}], "subject": assunto, "textContent": texto,
             "htmlContent": html}
    try:
        _post("https://api.brevo.com/v3/smtp/email", corpo, {"api-key": chave})
    except urllib.error.HTTPError as e:
        motivo = e.read().decode(errors="replace")[:200].replace(para, mascarar(para))
        print("e-mail recusado pelo Brevo:", e.code, motivo, "para", mascarar(para))   # sem a chave e sem o e-mail inteiro
        if e.code in (401, 403):
            raise RuntimeError("O Brevo recusou o envio: a chave de API é inválida, o IP do servidor está bloqueado "
                               "(Security → Authorised IPs) ou o remetente ainda não foi verificado.") from e
        if e.code == 400:
            raise RuntimeError("O Brevo recusou o e-mail (dados inválidos). Confira se EMAIL_REMETENTE é o e-mail verificado.") from e
        if e.code == 429:
            raise RuntimeError("O Brevo atingiu o limite de envios. Tente de novo mais tarde.") from e
        raise RuntimeError(f"O serviço de e-mail recusou o envio (HTTP {e.code}).") from e


def _enviar_resend(chave: str, para: str, assunto: str, texto: str, html: str) -> None:
    corpo = {"from": os.getenv("EMAIL_REMETENTE", "No Ponto <onboarding@resend.dev>"), "to": [para], "subject": assunto, "text": texto, "html": html}
    try:
        _post("https://api.resend.com/emails", corpo, {"Authorization": f"Bearer {chave}"})
    except urllib.error.HTTPError as e:
        motivo = e.read().decode(errors="replace")[:300].replace(para, mascarar(para))
        print("e-mail recusado pelo Resend:", e.code, motivo)   # o motivo exato fica no log (sem a chave)
        if e.code == 403 and "resend.dev" in corpo["from"]:
            # Sem domínio verificado, o Resend só entrega no e-mail do dono da conta dele.
            raise RuntimeError("O envio de e-mail está em modo de teste e só chega ao e-mail do time. "
                               "Para receber no seu, falta verificar um domínio no serviço de e-mail.") from e
        raise RuntimeError(f"O serviço de e-mail recusou o envio (HTTP {e.code}).") from e


def enviar_email(para: str, assunto: str, texto: str, cartao: dict | None = None) -> None:
    """Envia pelo provedor de EMAIL_PROVEDOR, em HTML (app/email_html.py) e em texto simples juntos.
    `cartao` (de cartao_do_email) desenha o destaque com linha, horários e ponto. Levanta RuntimeError (texto em
    português, sem a chave) se falhar."""
    provedor = provedor_email()
    chave = os.getenv(CHAVES[provedor])
    if not chave: raise RuntimeError("Envio de e-mail não configurado no servidor.")
    (_enviar_brevo if provedor == "brevo" else _enviar_resend)(chave, para, assunto, texto + RODAPE, renderizar(assunto, texto, cartao, RODAPE))


def texto_do_aviso(info: dict, r: dict) -> tuple[str, str]:
    sair = info["sair_em_min"]
    assunto = f"{'Saia agora' if sair == 0 else f'Saia em {sair} min'}: {info['proximo']['servico']} no ponto {r['origem']['nome']}"
    return assunto, info["frase"]


def cartao_do_email(info: dict, r: dict) -> dict:
    """O destaque do e-mail: título curto e os números da previsão (só o que existe). Sem dado pessoal."""
    prox = info.get("proximo") or {}
    if info.get("problemas"): titulo, tom = "Pode haver problema no seu trajeto", "atencao"
    elif info.get("sair_em_min") is None: titulo, tom = "Nenhum ônibus que dê para pegar agora", "atencao"
    elif info["sair_em_min"] == 0: titulo, tom = "Saia agora", "ok"
    else: titulo, tom = f"Saia em {info['sair_em_min']} min", "ok"
    return {"titulo": titulo, "tom": tom, "linha": prox.get("servico") or r.get("linha"), "chegada": prox.get("chegada"),
            "sair_as": info.get("sair_as") if info.get("sair_em_min") is not None else None, "ponto": r["origem"]["nome"]}


class Avisos:
    """Roda em segundo plano: a cada minuto olha as rotinas de todas as contas e manda o e-mail do marco da vez."""

    def __init__(self, contas, previsor, relogio, enviar=enviar_email, intervalo_s=60, registro=None):
        self.contas, self.p, self.relogio, self.enviar, self.intervalo = contas, previsor, relogio, enviar, intervalo_s
        self.registro = registro
        self.enviados: dict[tuple, set[int]] = {}   # (conta, rotina, data) -> marcos já avisados (só na memória)
        self.ultimo_erro: str | None = None

    def rodada(self, T: float | None = None) -> int:
        T = self.relogio.agora() if T is None else T
        data = dt.datetime.fromtimestamp(T, RIO).date().isoformat()
        cache, mandados = {}, 0
        for conta in self.contas.todas():
            for i, r in enumerate(conta.get("rotinas", [])):
                if not r.get("avisar", True) or not na_janela(r, T): continue
                info = analisar(self.p, r, T, cache, self.registro)
                chave = (conta["user_id"], i, data)
                if info["problemas"] and "problema" not in self.enviados.get(chave, set()):   # o mais cedo possível, uma vez por dia
                    email = self.contas.email(conta["user_id"])
                    if email:
                        try:
                            self.enviar(email, *texto_do_problema(info, r), cartao=cartao_do_email(info, r))
                            self.enviados.setdefault(chave, set()).add("problema"); mandados += 1
                        except RuntimeError as e: self.ultimo_erro = str(e)
                if info["sair_em_min"] is None: continue
                marco = marco_da_vez(info["sair_em_min"], r.get("avisos_min") or MARCOS_PADRAO, self.enviados.get(chave, set()))
                if marco is None: continue
                email = self.contas.email(conta["user_id"])
                if not email: continue
                try:
                    self.enviar(email, *texto_do_aviso(info, r), cartao=cartao_do_email(info, r))
                except RuntimeError as e:
                    self.ultimo_erro = str(e); continue
                # marca este marco e os maiores: quem já recebeu "3 min" não recebe "5 min" depois
                self.enviados.setdefault(chave, set()).update(m for m in (r.get("avisos_min") or MARCOS_PADRAO) if m >= marco)
                mandados += 1
        if len(self.enviados) > 5000: self.enviados.clear()
        return mandados

    def _laco(self):
        while True:
            try: self.rodada()
            except Exception as e: print("falha nos avisos da agenda:", repr(e))
            time.sleep(self.intervalo)

    def iniciar(self):
        if not email_configurado():
            print(f"avisos da agenda desligados: falta {CHAVES[provedor_email()]} (EMAIL_PROVEDOR={provedor_email()})")
            return
        threading.Thread(target=self._laco, daemon=True).start()
