"""Bora com cliente falso: usa ferramentas, não inventa linha nem número, não manda a posição ao modelo."""
import json
from types import SimpleNamespace as NS

import app.bora as bora
from tests.test_triagem import ClienteFalso, chamada, usa


class FontesFalsas:
    def __init__(self, posicao=None):
        self.posicao, self.T, self.rotas_encontradas = posicao, 0, []
    def buscar_lugar(self, lugar): return {"lugar": lugar, "candidatos": [{"stop_id": "P1", "nome": "Praça Seca"}]}
    def rotas_diretas(self, origem, destino):
        self.rotas_encontradas = [{"servico": "371", "trecho": []}]
        return {"rotas": [{"servico": "371", "embarque": "Praça Seca", "desembarque": "Praça Tiradentes",
                           "minutos_ate_onibus": 4.2, "minutos_total": 65}]}
    def rotas_com_baldeacao(self, origem, destino):
        self.rotas_encontradas.append({"servico": "371 + 638", "trecho": []})
        return {"rotas": [{"servico": "371 + 638", "troca_em": "Engenheiro Nazareth", "esperar_na_troca_min": 0.7,
                           "minutos_ate_onibus": 4.2, "minutos_total": 68.5}]}
    def proximos_onibus(self, stop_id): return {"chegadas": []}
    def avisos_da_linha(self, servico): return {"avisos": []}


def final(resposta, opcoes=(), pergunta=False):
    corpo = {"resposta": resposta, "pergunta_de_volta": pergunta, "opcoes": list(opcoes)}
    return NS(stop_reason="end_turn", model="claude-haiku-5-5", content=[NS(type="text", text=json.dumps(corpo))])


OPCAO = {"servico": "371", "embarque": "Praça Seca", "desembarque": "Praça Tiradentes", "minutos_ate_onibus": 4.2, "minutos_total": 65}


def rodar(respostas, fontes=None, mensagem="Quero ir da Praça Seca para a Tiradentes"):
    cliente = ClienteFalso(respostas)
    return bora.conversar(mensagem, [], {"prioridade": "mais_rapido"}, fontes or FontesFalsas(), cliente=cliente), cliente


def test_bora_usa_ferramentas_e_responde_com_opcao_real():
    r, _ = rodar([usa(chamada("buscar_lugar", {"lugar": "Praça Seca"})),
                  usa(chamada("rotas_diretas", {"origem": "P1", "destino": "P2"}, "t2")),
                  final("A 371 chega na Praça Seca em cerca de 4 minutos.", [OPCAO])])
    assert r["situacao"] == "ok" and [o["servico"] for o in r["opcoes"]] == ["371"]
    assert [p.ferramenta for p in r["passos"]] == ["buscar_lugar", "rotas_diretas"] and r["rotas"]


def test_linha_inventada_sai_e_numero_inventado_volta_para_correcao():
    inventada = dict(OPCAO, servico="999")
    r, cliente = rodar([usa(chamada("rotas_diretas", {"origem": "P1", "destino": "P2"})),
                        final("A 371 chega em 2 minutos.", [OPCAO, inventada]),
                        final("A 371 chega em cerca de 4 minutos.", [OPCAO, inventada])])
    assert len(cliente.pedidos) == 3 and r["situacao"] == "ok"
    assert [o["servico"] for o in r["opcoes"]] == ["371"]


def test_posicao_do_aparelho_nunca_vai_para_o_modelo():
    _, cliente = rodar([final("De onde você sai?", pergunta=True)], fontes=FontesFalsas(posicao=(-22.9, -43.2)))
    primeira = cliente.pedidos[0]["messages"][0]["content"]
    assert "-22.9" not in primeira and "-43.2" not in primeira and '"localizacao_liberada": true' in primeira


def test_sem_chave_responde_fora_do_ar(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    r = bora.conversar("oi, quero ir ao centro", [], {}, FontesFalsas())
    assert r["situacao"] == "indisponivel" and r["resposta"]


def test_historico_comeca_pela_pessoa_e_alterna():
    h = bora._historico([{"papel": "bora", "texto": "oi"}, {"papel": "cidadao", "texto": "a"},
                         {"papel": "cidadao", "texto": "b"}, {"papel": "bora", "texto": "c"}, {"papel": "cidadao", "texto": "d"}])
    assert [m["role"] for m in h] == ["user", "assistant"] and h[0]["content"] == "a\nb"


def test_rota_publica_valida_e_limita(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.routes import bora as rota
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    rota._acessos.clear()
    api = FastAPI(); api.include_router(rota.router)
    api.state.modos = {"aovivo": (NS(), NS(agora=lambda: 0))}; api.state.padrao = "aovivo"
    monkeypatch.setattr(rota, "FontesBora", lambda *a: FontesFalsas())
    c = TestClient(api)
    assert c.post("/bora", json={"mensagem": "x"}).status_code == 422                          # curta demais
    assert c.post("/bora", json={"mensagem": "oi", "posicao": {"lat": 10, "lng": 10}}).status_code == 422   # fora do Rio
    codigos = [c.post("/bora", json={"mensagem": "quero ir ao centro"}).status_code for _ in range(8)]
    assert codigos[:4] == [200] * 4 and 429 in codigos


def test_baldeacao_entra_como_opcao_quando_veio_da_ferramenta():
    troca = dict(OPCAO, servico="371 + 638", minutos_total=68.5)
    r, _ = rodar([usa(chamada("rotas_com_baldeacao", {"origem": "P1", "destino": "P2"})),
                  final("Pegue a 371 e troque pela 638 em Engenheiro Nazareth. Cerca de 68 minutos no total.", [troca])])
    assert r["situacao"] == "ok" and [o["servico"] for o in r["opcoes"]] == ["371 + 638"]


def test_rota_repetida_nao_recalcula(monkeypatch):
    chamadas = []
    rota = {"servico": "371", "destino": "Centro", "embarque": {"nome": "Praça Seca", "metros": 0},
            "desembarque": {"nome": "Tiradentes"}, "onibus": [{"minutos_ate_embarque": 4.2}], "minutos_total": 65}
    monkeypatch.setattr(bora, "planejar", lambda *a, **k: chamadas.append(1) or [rota])
    monkeypatch.setattr(bora, "indice", lambda p: {"coords": {"P1": (-22.9, -43.3), "P2": (-22.9, -43.2)}})
    f = bora.FontesBora(NS(), 0)
    primeira = f.rotas_diretas("P1", "P2")
    segunda = f.rotas_diretas("P1", "P2")
    assert len(chamadas) == 1 and segunda["rotas"] == primeira["rotas"] and "observacao" in segunda
    assert len(f.rotas_encontradas) == 1


# --- blocos visuais ---
from app import bora_blocos

ROTA = {"servico": "371", "destino": "Centro", "minutos_total": 30.0, "caminhada_m": 240,
        "embarque": {"stop_id": "P1", "nome": "Praça Seca", "lat": -22.896, "lng": -43.352, "metros": 120},
        "desembarque": {"stop_id": "P2", "nome": "Tiradentes", "lat": -22.906, "lng": -43.182, "metros": 120},
        "onibus": [{"minutos_ate_embarque": 4.0, "minutos_no_onibus": 22.0}], "trecho": [[-22.89, -43.35], [-22.90, -43.18]],
        "_de": (-22.897, -43.353), "_para": (-22.907, -43.183)}
ROTA2 = dict(ROTA, servico="383", minutos_total=41.0, caminhada_m=500, onibus=[{"minutos_ate_embarque": 9.0, "minutos_no_onibus": 28.0}])


def test_blocos_tem_numeros_dos_dados_e_descartam_o_inventado():
    f = NS(rotas_encontradas=[ROTA, ROTA2], linhas_consultadas={}, p=NS(catalogo={"nomes": {}}), T=0)
    blocos = bora_blocos.montar([{"tipo": "rota", "servico": "371", "stop_id": "", "metrica": ""},
                                 {"tipo": "rota", "servico": "999", "stop_id": "", "metrica": ""},       # não veio de ferramenta
                                 {"tipo": "comparacao", "servico": "", "stop_id": "", "metrica": "minutos_total"},
                                 {"tipo": "proximos", "servico": "", "stop_id": "X", "metrica": ""}], f)   # ponto desconhecido
    assert [b["tipo"] for b in blocos] == ["rota", "comparacao"]
    rota, comp = blocos
    assert [e["modo"] for e in rota["linha_do_tempo"]] == ["a_pe", "espera", "onibus", "a_pe"]
    assert rota["linha_do_tempo"][2]["minutos"] == 22.0 and all(a["estimativa"] for a in rota["a_pe"])
    assert "_de" not in rota["rota"]
    assert [(i["rotulo"], i["valor"]) for i in comp["itens"]] == [("371", 30.0), ("383", 41.0)]


def test_rota_com_troca_tem_as_duas_linhas_no_diagrama():
    perna = lambda s, a, b: {"servico": s, "embarque": {"nome": a}, "desembarque": {"nome": b}, "onibus": [{"minutos_ate_embarque": 3.0, "minutos_no_onibus": 20.0}]}
    troca = dict(ROTA, servico="371 + 638", pernas=[perna("371", "Praça Seca", "Nazareth"), perna("638", "Nazareth", "Saens Peña")],
                 troca={"metros": 60, "espera_min": 2.0})
    modos = [(e["modo"], e.get("servico")) for e in bora_blocos.linha_do_tempo(troca)]
    assert modos == [("a_pe", None), ("espera", None), ("onibus", "371"), ("a_pe", None), ("espera", None), ("onibus", "638"), ("a_pe", None)]


def test_promessa_sem_consultar_volta_para_usar_as_ferramentas():
    r, cliente = rodar([final("Vou consultar a linha 371 agora. Um momento, por favor."),
                        usa(chamada("rotas_diretas", {"origem": "P1", "destino": "P2"})),
                        final("A 371 chega na Praça Seca em cerca de 4 minutos.", [OPCAO])], mensagem="como está a linha 371 agora?")
    assert r["situacao"] == "ok" and [p.ferramenta for p in r["passos"]] == ["rotas_diretas"]
    assert any("só prometeu" in str(m["content"]) for m in cliente.pedidos[1]["messages"])


def test_motivo_aparece_quando_a_ia_falha():
    import anthropic
    r, _ = rodar([anthropic.APIConnectionError(request=None)])
    assert r["situacao"] == "indisponivel" and r["motivo"].startswith("APIConnectionError")
