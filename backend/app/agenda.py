"""Agenda do passageiro: quando sair de casa para pegar o ônibus da rotina, e o aviso por e-mail.

É um algoritmo, não um agente: usa a previsão do Nível 1 no ponto de origem da rotina e desconta a caminhada até o
ponto e 1 min de folga. Não há IA aqui: o horário vem da previsão, e a frase é montada com os números dela.

Avisos por e-mail (docs/seguranca-lgpd.md):
- só para rotina com `avisar` ligado, num dia marcado, perto da hora planejada (de 40 min antes a 10 min depois);
- um e-mail por marco ("saia em 5 min", "saia em 3 min"...), uma vez por dia; o e-mail da pessoa é lido do Supabase Auth
  na hora de enviar e não é guardado na nossa tabela;
- só no modo ao vivo (horário real). O replay é um sábado gravado com horário simulado: não manda e-mail de verdade.
- envio pelo Resend (RESEND_API_KEY no Railway). Sem a chave, os avisos ficam desligados e a tela diz isso.
"""
import datetime as dt
import json
import os
import threading
import time
import urllib.error
import urllib.request

DIA = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]
RIO = dt.timezone(dt.timedelta(hours=-3))
FOLGA_S = 60                   # chegar ao ponto 1 min antes do ônibus
JANELA_ANTES_MIN = 40          # começa a olhar a rotina 40 min antes da hora planejada
JANELA_DEPOIS_MIN = 10         # e para 10 min depois
MARCOS_PADRAO = [5, 3]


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
    return item | {"proximo": {"servico": serv, "chega_em_min": chega, "chegada": hora_rio(t)}, "sair_em_min": sair, "sair_as": hora_rio(T + sair * 60),
                   "frase": frase, "depois": [{"servico": s, "chega_em_min": round((x - T) / 60)} for x, s in pegaveis[1:3]]}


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


# --- e-mail (Resend) ---
def email_configurado() -> bool: return bool(os.getenv("RESEND_API_KEY"))


def enviar_email(para: str, assunto: str, texto: str) -> None:
    """Envia pelo Resend. Levanta RuntimeError se não estiver configurado ou se o serviço recusar."""
    chave = os.getenv("RESEND_API_KEY")
    if not chave: raise RuntimeError("Envio de e-mail não configurado no servidor.")
    corpo = {"from": os.getenv("EMAIL_REMETENTE", "No Ponto <onboarding@resend.dev>"), "to": [para], "subject": assunto,
             "text": texto + "\n\n—\nNo Ponto, protótipo do Desafio Rio (não é serviço oficial da Prefeitura). "
                             "Dados: SMTR, Prefeitura do Rio de Janeiro. Para parar os avisos, desligue na sua agenda ou apague a conta."}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(corpo).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {chave}", "Content-Type": "application/json", "User-Agent": "no-ponto/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"O serviço de e-mail recusou o envio (HTTP {e.code}).") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError("Não foi possível falar com o serviço de e-mail.") from e


def texto_do_aviso(info: dict, r: dict) -> tuple[str, str]:
    sair = info["sair_em_min"]
    assunto = f"{'Saia agora' if sair == 0 else f'Saia em {sair} min'}: {info['proximo']['servico']} no ponto {r['origem']['nome']}"
    return assunto, info["frase"]


class Avisos:
    """Roda em segundo plano: a cada minuto olha as rotinas de todas as contas e manda o e-mail do marco da vez."""

    def __init__(self, contas, previsor, relogio, enviar=enviar_email, intervalo_s=60):
        self.contas, self.p, self.relogio, self.enviar, self.intervalo = contas, previsor, relogio, enviar, intervalo_s
        self.enviados: dict[tuple, set[int]] = {}   # (conta, rotina, data) -> marcos já avisados (só na memória)
        self.ultimo_erro: str | None = None

    def rodada(self, T: float | None = None) -> int:
        T = self.relogio.agora() if T is None else T
        data = dt.datetime.fromtimestamp(T, RIO).date().isoformat()
        cache, mandados = {}, 0
        for conta in self.contas.todas():
            for i, r in enumerate(conta.get("rotinas", [])):
                if not r.get("avisar", True) or not na_janela(r, T): continue
                info = quando_sair(self.p, r, T, cache)
                if info["sair_em_min"] is None: continue
                chave = (conta["user_id"], i, data)
                marco = marco_da_vez(info["sair_em_min"], r.get("avisos_min") or MARCOS_PADRAO, self.enviados.get(chave, set()))
                if marco is None: continue
                email = self.contas.email(conta["user_id"])
                if not email: continue
                try:
                    self.enviar(email, *texto_do_aviso(info, r))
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
            print("avisos da agenda desligados: falta RESEND_API_KEY")
            return
        threading.Thread(target=self._laco, daemon=True).start()
