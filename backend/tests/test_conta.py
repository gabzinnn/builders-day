"""Conta do passageiro: consentimento antes de tudo, rotina, quando sair e apagar a conta."""
from types import SimpleNamespace as NS

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.conta import Contas
from app.guards import cidadao
from app.routes import conta

T = 1767447000.0   # 2026-01-03T13:30:00Z, sábado

ROTINA = {"nome": "Trabalho", "origem": {"stop_id": "P1", "nome": "Praça Seca"}, "destino": {"stop_id": "P9", "nome": "Centro"},
          "linha": "371", "dias": ["seg", "sab"], "hora": "07:40", "minutos_ate_o_ponto": 5}


def montar(tmp_path, quem="u-1"):
    api = FastAPI(); api.include_router(conta.router)
    previsor = NS(proximos=lambda sid, t: [(T + 600, "SA-1", "371"), (T + 900, "SA-2", "383"), (T + 1500, "SA-3", "371")])
    api.state.contas, api.state.padrao = Contas(str(tmp_path / "contas")), "replay"
    api.state.modos = {"replay": (previsor, NS(agora=lambda: T))}
    api.dependency_overrides[cidadao] = lambda: quem
    return TestClient(api), api


def test_nada_e_guardado_sem_consentimento(tmp_path):
    c, _ = montar(tmp_path)
    assert c.get("/conta").status_code == 404
    assert c.put("/conta/rotinas", json={"rotinas": [ROTINA]}).status_code == 403
    assert c.post("/conta/consentimento", json={"aceito": False}).status_code == 422
    assert c.post("/conta/consentimento", json={"aceito": True}).json()["consentido_em"]


def test_rotina_e_quando_sair(tmp_path):
    c, _ = montar(tmp_path)
    c.post("/conta/consentimento", json={"aceito": True})
    assert c.put("/conta/rotinas", json={"rotinas": [ROTINA]}).status_code == 200
    agora = c.get("/conta/agora").json()
    r = agora["rotinas"][0]
    assert agora["hoje"] == "sab" and r["hoje"] and r["proximo"]["servico"] == "371" and r["proximo"]["chega_em_min"] == 10
    assert r["sair_em_min"] == 4 and "Saia em 4 minutos" in r["frase"]
    assert [d["servico"] for d in r["depois"]] == ["371"]


def test_validacao_e_conta_de_outra_pessoa(tmp_path):
    c, api = montar(tmp_path)
    c.post("/conta/consentimento", json={"aceito": True})
    for ruim in ({**ROTINA, "hora": "25:00"}, {**ROTINA, "dias": ["domingo"]}, {**ROTINA, "origem": {"stop_id": "x; drop", "nome": "a"}}):
        assert c.put("/conta/rotinas", json={"rotinas": [ruim]}).status_code == 422
    assert c.put("/conta/rotinas", json={"rotinas": [ROTINA] * 11}).status_code == 422
    api.dependency_overrides[cidadao] = lambda: "u-2"              # outra pessoa não vê nada da primeira
    assert c.get("/conta").status_code == 404


def test_apagar_conta_apaga_tudo(tmp_path):
    c, _ = montar(tmp_path)
    c.post("/conta/consentimento", json={"aceito": True}); c.put("/conta/rotinas", json={"rotinas": [ROTINA]})
    assert c.delete("/conta").json() == {"apagada": True}
    assert c.get("/conta").status_code == 404


def test_sem_login_nega(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co"); monkeypatch.setenv("SUPABASE_ANON_KEY", "x")
    c, api = montar(tmp_path); api.dependency_overrides.clear()
    assert c.get("/conta").status_code == 401


def test_testar_aviso(tmp_path, monkeypatch):
    c, api = montar(tmp_path)
    c.post("/conta/consentimento", json={"aceito": True}); c.put("/conta/rotinas", json={"rotinas": [ROTINA]})
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    assert c.post("/conta/rotinas/0/teste").status_code == 503          # sem chave do e-mail: avisa, não finge
    monkeypatch.setenv("RESEND_API_KEY", "teste")
    enviados = []
    monkeypatch.setattr(conta, "enviar_email", lambda para, assunto, texto, **k: enviados.append((para, assunto)))
    api.state.contas.email = lambda uid: "pessoa@exemplo.com"
    assert c.post("/conta/rotinas/5/teste").status_code == 404
    r = c.post("/conta/rotinas/0/teste").json()
    assert r["enviado"] and enviados[0][0] == "pessoa@exemplo.com" and enviados[0][1].startswith("[Teste] Saia em 4 min")
    assert c.get("/conta/agora").json()["avisos_por_email"] is True


def test_banco_fora_responde_503_e_nao_500(tmp_path):
    from app.conta import ContaIndisponivel
    from app.main import conta_indisponivel
    c, api = montar(tmp_path)
    api.add_exception_handler(ContaIndisponivel, conta_indisponivel)
    def falha(*a, **k): raise ContaIndisponivel()
    api.state.contas.ler = falha
    r = c.get("/conta")
    assert r.status_code == 503 and "indisponíveis" in r.json()["detail"]


def test_sugere_o_primeiro_onibus_que_da_para_pegar(tmp_path):
    c, api = montar(tmp_path)
    api.state.modos["replay"] = (NS(proximos=lambda sid, t: [(T + 180, "SA-1", "371"), (T + 540, "SA-2", "371")]), NS(agora=lambda: T))
    c.post("/conta/consentimento", json={"aceito": True}); c.put("/conta/rotinas", json={"rotinas": [ROTINA]})
    r = c.get("/conta/agora").json()["rotinas"][0]
    assert r["proximo"]["chega_em_min"] == 9 and r["sair_em_min"] == 3          # 9 min - 5 a pé - 1 de folga
    assert "você não pega" in r["frase"] and "Saia em 3 minutos" in r["frase"]


def test_minutos_ate_o_ponto_obrigatorio_e_ate_120(tmp_path):
    c, _ = montar(tmp_path)
    c.post("/conta/consentimento", json={"aceito": True})
    sem = {k: v for k, v in ROTINA.items() if k != "minutos_ate_o_ponto"}
    assert c.put("/conta/rotinas", json={"rotinas": [sem]}).status_code == 422
    assert c.put("/conta/rotinas", json={"rotinas": [{**ROTINA, "minutos_ate_o_ponto": 121}]}).status_code == 422
    assert c.put("/conta/rotinas", json={"rotinas": [{**ROTINA, "minutos_ate_o_ponto": 120}]}).status_code == 200
