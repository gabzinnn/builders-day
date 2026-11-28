"""Área da Prefeitura: guard em todo /admin, blocos validados, números verificados e auditoria do chat."""
from types import SimpleNamespace as NS

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.guards import prefeitura as operador
from app.prefeitura.blocos import Resposta
from app.prefeitura.chat import PERGUNTAS, Auditoria, por_palavras, responder
from app.prefeitura.dados import Dados
from app.registro import Registro
from app.routes import admin

T = 1767447000.0   # 2026-01-03T13:30:00Z (10:30 no Rio), horário do replay


def evento(i, tipo, servico, minutos_atras, stop="P1"):
    import datetime as dt
    quando = dt.datetime.fromtimestamp(T - minutos_atras * 60, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id_evento": f"x-v1-{i}", "detectado_em": quando, "tipo": tipo, "servico": servico, "id_veiculo": f"V{i}", "stop_id": stop,
            "descricao": f"{tipo} na {servico}", "evidencia": "teste", "confianca": 0.8, "modelo_detector": "regras"}


def estado(tmp_path):
    reg = Registro(str(tmp_path / "reg"))
    for i, (tipo, serv, m) in enumerate([("buraco", "371", 30), ("buraco", "371", 90), ("atraso", "371", 20), ("atraso", "483", 200),
                                          ("comboio", "483", 10), ("desvio", "629", 5), ("buraco", "371", -30)]):   # o último é futuro
        reg.salvar_evento(evento(i, tipo, serv, m))
    reg.salvar_triagem({"id_evento": "x-v1-0", "situacao": "ok", "modelo_triagem": "m", "parecer": {"recomendacao": "avisar", "confianca_triagem": 0.9,
                        "texto_sugerido": "Linha 371 com intervalo maior.", "justificativa": "j", "acao_operacional": "nenhuma"},
                        "revisao": {"situacao": "ok", "concorda": False, "modelo_revisor": "r", "argumento": "a"}})
    reg.salvar_decisao({"id_evento": "x-v1-0", "decisao_humana": "aceitou", "operador": "Equipe", "decidido_em": "2026-01-03T13:10:00Z",
                        "recomendacao": "avisar", "texto_final": "Linha 371 com intervalo maior."})
    prev = NS(catalogo={"nomes": {"P1": "Praça Seca"}}, servico={})
    return NS(registro=reg, replay=NS(agora=lambda: T), previsor=prev, modos={}, padrao="replay")


def test_ocorrencias_ignoram_o_futuro_e_trazem_ia_revisor_humano(tmp_path):
    d = Dados(estado(tmp_path))
    oc = d.ocorrencias()
    assert len(oc) == 6 and all(o["linha"] for o in oc)
    o = next(o for o in oc if o["id_evento"] == "x-v1-0")
    assert o["ia"]["recomendacao"] == "avisar" and o["revisor"]["concorda"] is False and o["humano"]["decisao"] == "aceitou"
    assert d.kpis()["linhas_afetadas"] == 3 and d.ranking_reforco()[0]["linha"] == "371"


def test_as_seis_perguntas_respondem_com_blocos_validos_e_numeros_verificados(tmp_path):
    d, aud = Dados(estado(tmp_path)), Auditoria(str(tmp_path / "aud"))
    for p in PERGUNTAS.values():
        r = responder(p, d, aud, quem="Equipe", usar_modelo=False)
        Resposta.model_validate(r.model_dump())          # schema fechado, sem HTML
        assert r.conclusao and len(r.sugestoes) == 2 and r.modo == "replay"
        assert r.verificado, (p, r.conclusao)
    assert len(aud.itens) == 6 and Auditoria(str(tmp_path / "aud")).itens[-1]["pergunta"]   # gravado em arquivo
    r = responder(PERGUNTAS["ocorrencias_recentes"], d, usar_modelo=False)
    assert next(b for b in r.blocos if b.tipo == "numero").valor == 5           # 2 h: tira o de 200 min e o futuro


def test_numero_errado_perde_o_selo(tmp_path):
    from app.prefeitura.blocos import Numero
    from app.prefeitura.chat import verificar
    d = Dados(estado(tmp_path))
    assert not verificar([Numero(rotulo="x", valor=99, chave="ocorrencias_dia")], d)


def test_roteamento_por_palavras_e_pergunta_desconhecida(tmp_path):
    assert por_palavras("quero o boletim pra imprensa") == "boletim" and por_palavras("qual a cor do céu") is None
    r = responder("qual a cor do céu?", Dados(estado(tmp_path)), usar_modelo=False)
    assert r.blocos == [] and r.sugestoes


def test_todo_admin_exige_login(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co"); monkeypatch.setenv("SUPABASE_ANON_KEY", "x")
    api = FastAPI(); api.include_router(admin.router); api.state.__dict__.update(vars(estado(tmp_path)))
    c = TestClient(api)
    for rota in ("kpis", "ocorrencias", "incidentes", "recomendacoes", "auditoria", "saude", "boletim"):
        assert c.get(f"/admin/{rota}").status_code == 401
    assert c.post("/admin/chat", json={"pergunta": "oi tudo bem"}).status_code == 401
    api.dependency_overrides[operador] = lambda: "Equipe"
    for rota in ("kpis", "ocorrencias", "incidentes", "recomendacoes", "auditoria", "saude", "boletim"):
        r = c.get(f"/admin/{rota}"); assert r.status_code == 200 and r.json().get("modo") == "replay", rota
    assert c.post("/admin/chat", json={"pergunta": PERGUNTAS["reforco"]}).json()["verificado"]


def test_precisao_nao_trava_com_o_replay_ocupado(tmp_path):
    """/admin/kpis carregava infinito: a precisão esperava a trava do replay. Agora desiste em ~2 s."""
    import threading, time as t
    est = estado(tmp_path)
    trava = threading.RLock()
    est.operacao = NS(trava=trava, det=NS(p=NS(no_ponto={})))
    pegou, solta = threading.Event(), threading.Event()
    def ocupa():
        with trava: pegou.set(); solta.wait(10)
    threading.Thread(target=ocupa, daemon=True).start(); pegou.wait(2)
    inicio = t.time()
    k = Dados(est).kpis()
    solta.set()
    assert t.time() - inicio < 4 and k["precisao_2min_pct"] is None and k["ocorrencias_do_dia"] == 6


def test_cadastro_de_operador_so_pela_prefeitura(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import app.routes.admin as admin
    chamadas = []
    monkeypatch.setattr(admin, "_supabase_admin", lambda m, c, corpo=None: chamadas.append((m, c, corpo)) or
                        {"id": "u1", "email": corpo["email"], "user_metadata": corpo["user_metadata"], "app_metadata": corpo["app_metadata"], "created_at": "x"})
    from app.main import app as api
    from app.guards import prefeitura
    api.dependency_overrides[prefeitura] = lambda: "Rita (time)"
    try:
        r = TestClient(api).post("/admin/operadores", json={"nome": "João", "email": "Joao@Exemplo.com", "senha": "abc12345"})
        assert r.status_code == 201 and r.json()["email"] == "joao@exemplo.com" and "senha" not in r.json()
        assert chamadas[0][2]["app_metadata"] == {"papel": "operador"} and chamadas[0][2]["email_confirm"] is True
        assert TestClient(api).post("/admin/operadores", json={"nome": "J", "email": "x", "senha": "1"}).status_code == 422
    finally:
        api.dependency_overrides.clear()
    assert TestClient(api).post("/admin/operadores", json={"nome": "João", "email": "j@e.com", "senha": "abc12345"}).status_code in (401, 503)


def _com_coords(tmp_path):
    d = Dados(estado(tmp_path))
    d._coords = {"P1": (-22.99, -43.50)}   # Zona Oeste (oeste de -43,36)
    return d


def test_incidente_vira_mapa_da_zona_oeste_sem_modelo(tmp_path):
    assert por_palavras("gere um mapa dos incidentes") == "mapa_ocorrencias" and por_palavras("quais problemas tivemos") == "mapa_ocorrencias"
    r = responder("gere um mapa dos incidentes que tivemos na zona oeste", _com_coords(tmp_path), usar_modelo=False)
    mapas = [b for b in r.blocos if b.tipo == "mapa"]
    assert mapas and mapas[0].marcadores and "Zona Oeste" in r.conclusao and "Ainda não sei" not in r.conclusao
    r2 = responder("incidentes na zona sul", _com_coords(tmp_path), usar_modelo=False)
    assert "Zona Sul" in r2.conclusao and not any(b.tipo == "mapa" for b in r2.blocos)


def test_pergunta_sem_sentido_pergunta_de_volta_com_opcoes_clicaveis(tmp_path):
    r = responder("qual a cor do céu?", Dados(estado(tmp_path)), usar_modelo=False)
    assert "Qual destas opções" in r.conclusao and 2 <= len(r.sugestoes) <= 4
    Resposta.model_validate(r.model_dump())
