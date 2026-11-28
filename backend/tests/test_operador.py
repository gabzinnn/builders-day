"""Fluxo de ponta a ponta sem IA nem Supabase: detector no replay -> fila -> triagem (falsa) -> operador -> CSVs."""
import csv
from types import SimpleNamespace as NS

from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.operacao as operacao
from app.triagem import revisor
from app.triagem.modelos import Revisao
from app.guards import operador
from app.registro import Registro
from app.routes import operador as rotas
from app.triagem.modelos import Parecer, Triagem
from scripts.exportar_csvs import DECISOES, EVENTOS, exportar
from tests.test_eventos import PONTOS, SHAPES, viagem


class ReplayFalso:
    def __init__(self, T): self.T = T
    def agora(self): return self.T


def previsor_falso(gps):
    return NS(shapes=SHAPES, pontos=PONTOS, gps=gps, servico={v: "371" for v in gps},
              catalogo={"nomes": {}, "linhas": {"371": {"S1": "Centro"}}}, preve=lambda v, sid, T: None,
              proximos=lambda sid, T: [])


def triagem_falsa(evento, fontes, avaliado_em):
    parecer = Parecer(confianca_triagem=0.8, recomendacao="avisar", nivel_comunicacao="aviso_ativo",
                      texto_sugerido="Linha 371 com intervalo maior que o normal.", justificativa="teste",
                      acao_operacional="nenhuma", precisa_olho_humano=False)
    return Triagem(id_evento=evento.id_evento, avaliado_em=avaliado_em, modelo_triagem="modelo-teste",
                   situacao="ok", parecer=parecer, passos=[])


def montar(tmp_path, monkeypatch):
    monkeypatch.setattr(operacao, "triar", triagem_falsa)
    monkeypatch.setattr(revisor, "revisar", lambda ev, parecer, fontes: Revisao(
        modelo_revisor="revisor-teste", situacao="ok", concorda=False, forca=0.9, argumento="ônibus chegando"))
    gps = {f"V{i}": viagem(1000 + 300 * i) for i in range(8)}
    replay = ReplayFalso(1000)
    reg = Registro(str(tmp_path / "registro"))
    op = operacao.Operacao(previsor_falso(gps), replay, reg)
    for T in range(1000, 1000 + 300 * 7 + 3000, 30):
        replay.T = T; op.tick()
    while not op.fila.empty(): op.triar_proximo()
    api = FastAPI(); api.include_router(rotas.router)
    api.state.registro, api.state.replay = reg, replay
    api.state.previsor = previsor_falso({})
    return api, reg


def test_fluxo_completo_ate_os_csvs(tmp_path, monkeypatch):
    api, reg = montar(tmp_path, monkeypatch)
    api.dependency_overrides[operador] = lambda: "Ana (time)"
    cliente = TestClient(api)
    fila = cliente.get("/eventos").json()
    assert fila and fila[0]["triagem"]["recomendacao"] == "avisar" and fila[0]["decisao"] is None
    assert fila[0]["revisao"]["concorda"] is False and fila[0]["precisa_olho_humano"]   # revisor discordou forte
    id_ev = fila[0]["id_evento"]
    assert cliente.post(f"/triagem/{id_ev}", json={"decisao_humana": "ajustou", "texto_final": ""}).status_code == 422
    r = cliente.post(f"/triagem/{id_ev}", json={"decisao_humana": "aceitou"})
    assert r.status_code == 200 and r.json()["operador"] == "Ana (time)"
    assert r.json()["texto_final"] == "Linha 371 com intervalo maior que o normal."
    assert cliente.get("/eventos").json()[-1]["decisao"]["decisao_humana"] == "aceitou"
    assert cliente.post("/triagem/nao-existe", json={"decisao_humana": "aceitou"}).status_code == 404

    api.dependency_overrides.clear()                                           # avisos são públicos
    avisos = cliente.get("/avisos", params={"servico": "371"}).json()["avisos"]
    assert [a["texto"] for a in avisos] == ["Linha 371 com intervalo maior que o normal."]
    assert cliente.get("/avisos", params={"servico": "999"}).json()["avisos"] == []
    assert cliente.get("/avisos", params={"servico": "371; drop"}).status_code == 422

    exportar(Registro(str(tmp_path / "registro")), str(tmp_path / "entregas"))   # relido do arquivo
    with open(tmp_path / "entregas" / "decisoes.csv") as f: linhas = list(csv.DictReader(f))
    assert list(linhas[0]) == DECISOES and linhas[0]["decisao_humana"] == "aceitou"
    with open(tmp_path / "entregas" / "eventos.csv") as f: assert list(csv.DictReader(f).fieldnames) == EVENTOS

    api.dependency_overrides[operador] = lambda: "Ana (time)"                # mesmo conteúdo pela rota
    via_rota = cliente.get("/operador/exportar/decisoes.csv")
    assert via_rota.status_code == 200 and via_rota.text.splitlines()[0] == ",".join(DECISOES)
    assert "aceitou" in via_rota.text
    assert cliente.get("/operador/exportar/outra.csv").status_code == 422
    c = cliente.get("/operador/concordancia").json()
    assert c["com_parecer_da_ia"] == 1 and c["concordancia_estrita_pct"] == 100.0
    assert c["revisor_discordou"] == 1 and c["operadora_deu_razao_ao_revisor"] == 0

def test_rotas_do_operador_negam_sem_login(tmp_path, monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    api, _ = montar(tmp_path, monkeypatch)
    cliente = TestClient(api)
    assert cliente.get("/eventos").status_code == 503                       # login não configurado: nega
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co"); monkeypatch.setenv("SUPABASE_ANON_KEY", "x")
    assert cliente.get("/eventos").status_code == 401                       # sem token


def test_aviso_rejeitado_nao_chega_ao_passageiro(tmp_path, monkeypatch):
    api, reg = montar(tmp_path, monkeypatch)
    api.dependency_overrides[operador] = lambda: "Ana (time)"
    cliente = TestClient(api)
    for a in cliente.get("/eventos").json():
        cliente.post(f"/triagem/{a['id_evento']}", json={"decisao_humana": "rejeitou"})
    assert cliente.get("/avisos", params={"servico": "371"}).json()["avisos"] == []


def test_fila_mostra_so_a_volta_atual(tmp_path, monkeypatch):
    api, reg = montar(tmp_path, monkeypatch)
    reg.salvar_evento({"id_evento": "velha-v1-ev-0001", "detectado_em": "2026-01-03T13:00:00Z", "tipo": "buraco", "servico": "371",
                       "id_veiculo": "", "stop_id": "", "descricao": "", "evidencia": "", "confianca": 0.7, "modelo_detector": "x"})
    reg.salvar_triagem({"id_evento": "velha-v1-ev-0001", "situacao": "indisponivel", "parecer": None, "passos": []})
    api.state.operacao = NS(execucao="nova", volta=1)
    cliente = TestClient(api); api.dependency_overrides[operador] = lambda: "Ana (time)"
    assert all(not a["id_evento"].startswith("velha") for a in cliente.get("/eventos").json())
    assert any(a["id_evento"].startswith("velha") for a in cliente.get("/eventos", params={"todas": True}).json())
