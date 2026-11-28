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
    assert sem["sair_em_min"] is None and "não dá tempo" in sem["frase"]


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
    av = Avisos(contas, previsor([10]), relogio, enviar=lambda para, assunto, texto, **k: enviados.append(assunto))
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


def test_problema_de_atraso_e_alternativas(monkeypatch):
    from app import agenda as ag
    import app.previsao.planejador  # noqa: F401  (importa antes de trocar o índice, senão ele guarda o falso)
    rot = {**ROTINA, "hora": "10:32"}                                  # quer pegar às 10:32; o ônibus só passa 10:45
    monkeypatch.setattr("app.previsao.rotas.indice", lambda p: {"coords": {"P1": (-22.9, -43.3), "P9": (-22.91, -43.18)}})
    rota = {"servico": "383", "pernas": [{"servico": "383"}], "embarque": {"nome": "Rua A", "metros": 120},
            "onibus": [{"minutos_ate_embarque": 4}], "minutos_total": 38}
    outra_da_mesma_linha = {**rota, "servico": "371", "pernas": [{"servico": "371"}]}
    monkeypatch.setattr("app.previsao.planejador.planejar_rotas", lambda *a, **k: [outra_da_mesma_linha, rota])
    info = ag.analisar(previsor([15]), rot, T, {})
    assert info["problemas"] and "13 min depois" in info["problemas"][0]
    assert [a["linhas"] for a in info["alternativas"]] == [["383"]]      # tira a própria linha da rotina
    assunto, texto = ag.texto_do_problema(info, rot)
    assert "Atenção" in assunto and "383" in texto and "Rua A" in texto


def test_sem_problema_nao_busca_alternativa(monkeypatch):
    from app import agenda as ag
    monkeypatch.setattr("app.previsao.planejador.planejar_rotas", lambda *a, **k: (_ for _ in ()).throw(AssertionError("não devia buscar")))
    info = ag.analisar(previsor([10]), ROTINA, T, {})                   # 10:45 planejado, ônibus às 10:40: tudo certo
    assert info["problemas"] == [] and info["alternativas"] == []


def test_evento_do_detector_vira_problema_e_email_sai_uma_vez(tmp_path, monkeypatch):
    from app import agenda as ag
    from app.registro import Registro
    reg = Registro(str(tmp_path / "reg"))
    reg.salvar_evento({"id_evento": "e1", "detectado_em": "2026-01-03T13:20:00Z", "tipo": "buraco", "servico": "371", "id_veiculo": "", "stop_id": "P1",
                       "descricao": "d", "evidencia": "e", "confianca": 0.9, "modelo_detector": "regras"})
    monkeypatch.setattr(ag, "alternativas", lambda *a, **k: [])
    contas = Contas(str(tmp_path / "c")); contas.salvar("u-1", consentido_em="x", rotinas=[ROTINA]); contas.email = lambda uid: "p@ex.com"
    enviados = []
    av = Avisos(contas, previsor([20]), NS(agora=lambda: T), enviar=lambda para, assunto, texto, **k: enviados.append(assunto), registro=reg)
    av.rodada(T); av.rodada(T)
    assert sum("Atenção" in a for a in enviados) == 1                    # o aviso de problema sai uma vez só


def test_baldeacao_sai_mais_tarde_quando_o_segundo_onibus_demora():
    # 107 passa em casa aos 8, 15 e 25 min e leva 14 min até a troca; o 485 só passa na troca aos 42 min.
    r = ROTINA | {"linha": "107", "baldeacao": {"linha": "485", "embarque": {"stop_id": "B1", "nome": "Praia de Botafogo"},
                                                 "destino": {"stop_id": "F1", "nome": "Fundão"}, "minutos_troca": 2}}
    chegadas = {"P1": [(T + m * 60, f"V{m}", "107") for m in (8, 15, 25)], "B1": [(T + 42 * 60, "X1", "485")]}
    p = NS(proximos=lambda sid, t, h=1800: chegadas.get(sid, []), preve=lambda v, sid, t: T + (int(v[1:]) + 14) * 60 if sid == "P9" else None)
    info = quando_sair(p, r, T, {})
    # o das 25 chega à troca aos 39 + 2 min a pé = 41: não dá 3 min de folga. O das 15 chega aos 29 (+2 = 31): folga de 11 min.
    assert info["proximo"]["chega_em_min"] == 15 and info["sair_em_min"] == 9
    assert info["troca"]["servico"] == "485" and info["troca"]["folga_min"] == 11 and info["troca"]["sairia_antes_min"] == 7
    assert "Não adianta sair antes" in info["frase"]


def test_resend_403_em_modo_teste_explica(monkeypatch):
    import io, urllib.error
    monkeypatch.setenv("RESEND_API_KEY", "x"); monkeypatch.delenv("EMAIL_REMETENTE", raising=False)
    def recusa(*a, **k): raise urllib.error.HTTPError("u", 403, "Forbidden", {}, io.BytesIO(b'{"message":"only your own email"}'))
    monkeypatch.setattr(agenda.urllib.request, "urlopen", recusa)
    try: agenda.enviar_email("a@b.c", "x", "y"); assert False
    except RuntimeError as e: assert "modo de teste" in str(e)


# --- Brevo (EMAIL_PROVEDOR=brevo): cliente HTTP falso, nada sai da máquina ---
def _brevo(monkeypatch, resposta):
    import io, json, urllib.error
    monkeypatch.setenv("EMAIL_PROVEDOR", "brevo"); monkeypatch.setenv("BREVO_API_KEY", "chave-secreta")
    monkeypatch.setenv("EMAIL_REMETENTE", "No Ponto <time@gmail.com>"); monkeypatch.delenv("RESEND_API_KEY", raising=False)
    pedidos = []
    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"messageId":"1"}'
    def falso(req, timeout=None):
        pedidos.append((req, timeout, json.loads(req.data)))
        if resposta == "rede": raise urllib.error.URLError("sem rede")
        if resposta != 201: raise urllib.error.HTTPError(req.full_url, resposta, "x", {}, io.BytesIO(b'{"message":"maria@x.com bloqueado"}'))
        return Resp()
    monkeypatch.setattr(agenda.urllib.request, "urlopen", falso)
    return pedidos


def test_brevo_envia_com_remetente_e_timeout(monkeypatch):
    pedidos = _brevo(monkeypatch, 201)
    assert agenda.email_configurado()
    agenda.enviar_email("maria@x.com", "Saia em 5 min", "texto")
    req, timeout, corpo = pedidos[0]
    assert req.full_url == "https://api.brevo.com/v3/smtp/email" and req.get_header("Api-key") == "chave-secreta" and timeout == 10
    assert corpo["sender"] == {"name": "No Ponto", "email": "time@gmail.com"} and corpo["to"] == [{"email": "maria@x.com"}]
    assert corpo["textContent"].startswith("texto") and "No Ponto, protótipo" in corpo["textContent"]


def test_brevo_401_explica_sem_vazar_chave_nem_email(monkeypatch, capsys):
    _brevo(monkeypatch, 401)
    try: agenda.enviar_email("maria@x.com", "x", "y"); assert False
    except RuntimeError as e: msg = str(e)
    assert "chave de API" in msg and "remetente" in msg and "chave-secreta" not in msg
    log = capsys.readouterr().out
    assert "maria@x.com" not in log and "m***@x.com" in log and "chave-secreta" not in log


def test_brevo_sem_rede_e_sem_remetente(monkeypatch):
    _brevo(monkeypatch, "rede")
    try: agenda.enviar_email("a@b.c", "x", "y"); assert False
    except RuntimeError as e: assert "Não foi possível falar" in str(e)
    monkeypatch.delenv("EMAIL_REMETENTE")
    try: agenda.enviar_email("a@b.c", "x", "y"); assert False
    except RuntimeError as e: assert "EMAIL_REMETENTE" in str(e)


def test_provedor_padrao_continua_resend(monkeypatch):
    monkeypatch.delenv("EMAIL_PROVEDOR", raising=False); monkeypatch.setenv("BREVO_API_KEY", "x"); monkeypatch.delenv("RESEND_API_KEY", raising=False)
    assert agenda.provedor_email() == "resend" and not agenda.email_configurado()
    monkeypatch.setenv("EMAIL_PROVEDOR", "BREVO"); assert agenda.email_configurado()
    assert agenda.separar_remetente("eu@gmail.com") == ("No Ponto", "eu@gmail.com") and agenda.mascarar("ab@c.d") == "a***@c.d"
