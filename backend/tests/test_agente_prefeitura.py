"""Agente do "Pergunte aos dados": ferramentas de leitura, blocos validados, números recontados e limites."""
from types import SimpleNamespace as NS

from app.prefeitura import agente
from app.prefeitura.blocos import Mapa, Numero, Resposta
from app.prefeitura.chat import Auditoria, responder
from app.prefeitura.dados import Dados
from tests.test_prefeitura import estado


class ClienteFalso:
    """Faz o papel da API: devolve, em ordem, as rodadas roteirizadas (listas de chamadas de ferramenta)."""
    def __init__(self, rodadas):
        self.rodadas, self.recebido = list(rodadas), []
        self.messages = self

    def create(self, **kw):
        self.recebido.append(kw)
        usos = self.rodadas.pop(0)
        conteudo = [NS(type="tool_use", id=f"t{i}", name=n, input=p) for i, (n, p) in enumerate(usos)]
        return NS(content=conteudo, stop_reason="tool_use", usage=NS(input_tokens=1000, output_tokens=200))


def resposta_final(valor):
    return [("responder", {"conclusao": f"A linha 371 teve {valor} buracos de intervalo no replay.",
                           "blocos": [{"tipo": "numero", "rotulo": "Buracos na 371", "valor": valor, "chave": "c1.grupo.371"},
                                      {"tipo": "tabela", "titulo": "Por linha", "colunas": ["Linha", "Buracos"], "linhas": [["371", valor]]},
                                      {"tipo": "mapa", "titulo": "Onde", "alt": "x", "filtros": {"tipo": "buraco"}}],
                           "sugestoes": ["E os atrasos?"]})]


def test_agente_pesquisa_responde_em_blocos_e_verifica(tmp_path):
    d = Dados(estado(tmp_path))
    cli = ClienteFalso([[("agregar", {"por": "linha", "tipo": "buraco"})], resposta_final(2)])
    res = agente.perguntar("Quantos buracos teve a 371?", d, cliente=cli)
    assert res["verificado"], res
    num = next(b for b in res["blocos"] if isinstance(b, Numero))
    assert num.valor == 2 and num.verificado
    assert any(isinstance(b, Mapa) for b in res["blocos"])               # mapa montado pelo sistema
    assert res["consultas"][0].ferramenta == "agregar" and res["uso"]["passos"] == 2
    resultado = cli.recebido[1]["messages"][2]["content"][0]["content"]   # o modelo viu o resultado real da consulta
    assert '"c1.grupo.371": 2' in resultado


def test_numero_inventado_perde_o_selo(tmp_path):
    d = Dados(estado(tmp_path))
    res = agente.perguntar("Quantos buracos teve a 371?", d, cliente=ClienteFalso([[("agregar", {"por": "linha", "tipo": "buraco"})], resposta_final(7)]))
    assert not res["verificado"]
    assert any(b.tipo == "texto" and "Conferência automática" in b.texto for b in res["blocos"])


def test_bloco_invalido_volta_como_erro_e_o_modelo_corrige(tmp_path):
    d = Dados(estado(tmp_path))
    ruim = [("responder", {"conclusao": "x", "blocos": [{"tipo": "html", "conteudo": "<b>oi</b>"}]})]
    cli = ClienteFalso([[("agregar", {"por": "linha", "tipo": "buraco"})], ruim, resposta_final(2)])
    res = agente.perguntar("Quantos buracos?", d, cliente=cli)
    assert res["verificado"] and cli.recebido[2]["messages"][4]["content"][0]["is_error"]


def test_limite_de_passos_sem_resposta_cai_no_plano_b(tmp_path):
    d = Dados(estado(tmp_path))
    cli = ClienteFalso([[("indicadores", {})]] * agente.MAX_PASSOS)
    assert agente.perguntar("loop", d, cliente=cli) is None and len(cli.recebido) == agente.MAX_PASSOS


def test_ferramentas_sem_dado_pessoal_e_com_limite(tmp_path):
    d = Dados(estado(tmp_path))
    r = agente.Rodada(d, "p")
    dec = r.executar("consultar_decisoes", {})
    assert dec["total"] == 1 and "Equipe" not in str(dec)                 # nome do operador não sai
    ev = r.executar("consultar_eventos", {"limite": 2})
    assert ev["total"] == 6 and len(ev["eventos"]) == 2
    cmp_ = r.executar("comparar_periodos", {"a_desde_min_atras": 120, "a_ate_min_atras": 60, "b_desde_min_atras": 60, "b_ate_min_atras": 0})
    assert (cmp_["a"], cmp_["b"]) == (1, 4)
    for i, (nome, p) in enumerate(r.chamadas):                             # recontagem independente bate com as ferramentas
        for chave, (j, fato, valor) in r.fatos.items():
            if j == i and (novo := agente.recalcular(d, nome, p, fato)) is not None: assert novo == valor, (nome, fato)


def test_chat_usa_o_agente_na_pergunta_livre_e_grava_auditoria(tmp_path, monkeypatch):
    d, aud = Dados(estado(tmp_path)), Auditoria(str(tmp_path / "aud"))
    cli = ClienteFalso([[("agregar", {"por": "linha", "tipo": "buraco"})], resposta_final(2)])
    monkeypatch.setattr(agente, "perguntar", lambda p, d: _real(p, d, cliente=cli))
    r = responder("Quantos buracos teve a 371?", d, aud, quem="Equipe")
    Resposta.model_validate(r.model_dump())
    assert r.roteamento == "agente" and r.modelo_ia and r.verificado and aud.itens[-1]["uso"]["passos"] == 2


_real = agente.perguntar


def test_replay_nunca_diz_hoje(tmp_path):
    from app.prefeitura.chat import PERGUNTAS
    d = Dados(estado(tmp_path))
    for p in PERGUNTAS.values():
        r = responder(p, d, usar_modelo=False)
        assert "hoje" not in r.model_dump_json(include={"conclusao", "blocos"}).lower(), p


def test_resposta_estranha_do_modelo_nunca_derruba_o_chat(tmp_path, monkeypatch):
    """Reproduz o 500 no ar: o modelo mandou `responder` sem argumentos ou com `blocos` como objeto."""
    for estranha in ([("responder", None)], [("responder", {"conclusao": "x", "blocos": {"tipo": "texto", "texto": "oi"}})]):
        d = Dados(estado(tmp_path))
        cli = ClienteFalso([estranha] + [[("responder", {"conclusao": "ok", "blocos": []})]] * 6)
        monkeypatch.setattr(agente, "_cliente", lambda: cli)
        r = responder("pergunta livre qualquer", d, None, quem="x")
        Resposta.model_validate(r.model_dump())


def test_agente_que_explode_cai_no_roteador(tmp_path, monkeypatch):
    def explode(p, d): raise RuntimeError("falha inesperada")
    monkeypatch.setattr(agente, "perguntar", explode)
    r = responder("quais linhas mais atrasaram?", Dados(estado(tmp_path)), None, quem="x")
    assert r.roteamento != "agente" and r.conclusao


def test_zona_pela_posicao():
    assert agente.zona(-23.00, -43.36 - 0.05) == "Zona Oeste"      # Barra
    assert agente.zona(-22.90, -43.56) == "Zona Oeste"             # Campo Grande
    assert agente.zona(-22.97, -43.19) == "Zona Sul"               # Copacabana
    assert agente.zona(-22.905, -43.18) == "Centro"
    assert agente.zona(-22.92, -43.23) == "Zona Norte"             # Tijuca
    assert agente.zona(-22.80, -43.20) == "Ilha do Governador"
    assert agente.zona(None, None) == "sem local"


def test_agregar_e_filtrar_por_zona(tmp_path):
    est = estado(tmp_path)
    d = Dados(est)
    d._coords = {"P1": (-22.90, -43.50)}                            # Praça Seca fica na Zona Oeste
    r = agente.Rodada(d, "teve ocorrência na zona oeste?")
    ag = r.executar("agregar", {"por": "zona"})
    assert ag["grupos"][0] == {"chave": "Zona Oeste", "quantidade": 6}
    ev = r.executar("consultar_eventos", {"zona": "Zona Sul"})
    assert ev["total"] == 0


def test_horario_enviado_ao_modelo_e_hora_do_rio(tmp_path):
    d = Dados(estado(tmp_path))
    cli = ClienteFalso([[("indicadores", {})], resposta_final(2)])
    agente.perguntar("x", d, cliente=cli)
    primeira = cli.recebido[0]["messages"][0]["content"]
    assert "10:30" in primeira and "13:30" not in primeira         # T do teste = 13:30Z = 10:30 no Rio
    assert '"horario_dos_dados_hora_do_rio": "10:30"' in cli.recebido[1]["messages"][2]["content"][0]["content"]
