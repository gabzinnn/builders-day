"""Testes da triagem sem chamar a API: um cliente falso devolve respostas roteirizadas.
Rodar de dentro de backend/: python -m pytest -q tests
"""
import json
from types import SimpleNamespace as NS

import anthropic

from app.triagem import guarda
from app.triagem.agente import triar
from app.triagem.modelos import Evento

EVENTO = Evento(id_evento="ev-teste", detectado_em="2026-01-03T14:08:40Z", tipo="buraco", servico="371",
                stop_id="4124O00003C0", descricao="Intervalo de 31 min no ponto. Mediana da última hora: 9 min.",
                evidencia="passagens de SA-00412 às 13:37:10Z e de SA-01877 às 14:08:22Z", confianca=0.72,
                modelo_detector="regra-intervalo-v1")


class FontesTeste:
    """Fontes mínimas para o teste. Só existe nos testes: no deploy as fontes vêm do replay."""
    def ver_evento(self, id_evento): return EVENTO.model_dump()
    def passagens_no_ponto(self, stop_id, servico, minutos): return {"intervalos_min": [9, 31], "mediana_min": 9}
    def proximas_chegadas(self, stop_id, servico): return {"chegadas": [{"id_veiculo": "SA-00933", "minutos": 6.4}]}
    def vizinhos_da_linha(self, servico): return {"veiculos": []}
    def qualidade_gps(self, id_veiculo): return {"segundos_desde_ultimo": 12}
    def planejado(self, servico): return {"intervalo_planejado_min": 10}
    def decisoes_parecidas(self, tipo, servico): return {"decisoes": []}


def chamada(nome, entrada, id_="t1"):
    return NS(type="tool_use", name=nome, input=entrada, id=id_)


def final(**campos):
    parecer = {"confianca_triagem": 0.8, "recomendacao": "avisar", "nivel_comunicacao": "aviso_ativo",
               "texto_sugerido": "Linha 371: próximo ônibus em cerca de 6 minutos.", "justificativa": "Intervalo de 31 min.",
               "acao_operacional": "nenhuma", "precisa_olho_humano": False, **campos}
    return NS(stop_reason="end_turn", model="claude-sonnet-5-5", content=[NS(type="text", text=json.dumps(parecer))])


def usa(*blocos):
    return NS(stop_reason="tool_use", model="claude-sonnet-5-5", content=list(blocos))


class ClienteFalso:
    def __init__(self, respostas):
        self.respostas, self.pedidos = list(respostas), []
        self.beta = NS(messages=NS(create=self._create))
        self.messages = NS(create=self._create)   # o revisor usa a API sem beta

    def _create(self, **pedido):
        self.pedidos.append(pedido)
        r = self.respostas.pop(0)
        if isinstance(r, Exception): raise r
        return r


def test_agente_investiga_e_registra_os_passos():
    cliente = ClienteFalso([usa(chamada("passagens_no_ponto", {"stop_id": "4124O00003C0", "servico": "371", "minutos": 60}),
                                chamada("proximas_chegadas", {"stop_id": "4124O00003C0", "servico": "371"}, "t2")),
                            final()])
    t = triar(EVENTO, FontesTeste(), cliente=cliente)
    assert t.situacao == "ok" and t.parecer.recomendacao == "avisar"
    assert [p.ferramenta for p in t.passos] == ["passagens_no_ponto", "proximas_chegadas"]
    assert not t.parecer.precisa_olho_humano


def test_numero_inventado_volta_para_o_agente_e_depois_vai_ao_humano():
    inventado = final(texto_sugerido="Linha 371: próximo ônibus em 3 minutos.")
    cliente = ClienteFalso([inventado, inventado])
    t = triar(EVENTO, FontesTeste(), cliente=cliente)
    assert len(cliente.pedidos) == 2                       # uma correção pedida
    pedidos_de_correcao = [m for m in cliente.pedidos[1]["messages"] if "reprovou" in str(m["content"])]
    assert len(pedidos_de_correcao) == 1
    assert t.situacao == "texto_reprovado" and t.parecer.texto_sugerido == ""
    assert t.parecer.precisa_olho_humano


def test_correcao_aceita_na_segunda_tentativa():
    corrigido = final(texto_sugerido="Linha 371 com intervalo maior que o normal neste ponto.")
    cliente = ClienteFalso([final(texto_sugerido="Linha 371: próximo ônibus em 3 minutos."), corrigido])
    assert triar(EVENTO, FontesTeste(), cliente=cliente).situacao == "ok"


def test_confianca_baixa_chama_o_humano():
    duvida = final(confianca_triagem=0.3, recomendacao="nao_avisar", nivel_comunicacao="nenhum", texto_sugerido="")
    t = triar(EVENTO, FontesTeste(), cliente=ClienteFalso([duvida]))
    assert t.parecer.precisa_olho_humano


def test_limite_de_ferramentas_desliga_as_ferramentas():
    muitas = [usa(chamada("proximas_chegadas", {"stop_id": "4124O00003C0", "servico": "371"}, f"t{i}")) for i in range(6)]
    cliente = ClienteFalso(muitas + [final()])
    triar(EVENTO, FontesTeste(), cliente=cliente)
    assert cliente.pedidos[-1]["tool_choice"] == {"type": "none"}


def test_api_fora_do_ar_deixa_para_o_humano():
    erro = anthropic.APIConnectionError(request=None)
    t = triar(EVENTO, FontesTeste(), cliente=ClienteFalso([erro]))
    assert t.situacao == "indisponivel" and t.parecer is None


def test_guarda_aceita_hora_do_rio_e_arredondamento():
    fontes = [{"chegada_prevista": "2026-01-03T14:16:00Z", "minutos": 6.4}]
    assert guarda.conferir("Linha 371 às 11h16, em cerca de 6 minutos.", fontes) == ["o número 371 não aparece no evento nem nas ferramentas"]
    assert guarda.conferir("Linha 371 às 11h16, em cerca de 6 minutos.", fontes + [{"servico": "371"}]) == []


def test_guarda_reprova_texto_longo():
    assert any("caracteres" in p for p in guarda.conferir("a" * 141, []))


def test_api_recusa_o_fallback_e_a_triagem_segue_sem_ele(monkeypatch):
    import httpx
    import app.triagem.agente as agente
    monkeypatch.setattr(agente, "_usar_fallback", True)
    recusa = anthropic.BadRequestError("fallbacks: not supported", response=httpx.Response(400, request=httpx.Request("POST", "https://x")), body=None)
    cliente = ClienteFalso([final(texto_sugerido="", recomendacao="nao_avisar", nivel_comunicacao="nenhum")])
    cliente.beta = NS(messages=NS(create=lambda **p: (_ for _ in ()).throw(recusa)))
    t = triar(EVENTO, FontesTeste(), cliente=cliente)
    assert t.situacao == "ok" and not agente._usar_fallback and "betas" not in cliente.pedidos[0]


def test_motivo_fica_registrado_quando_a_ia_nao_responde():
    t = triar(EVENTO, FontesTeste(), cliente=ClienteFalso([anthropic.APIConnectionError(request=None)]))
    assert t.situacao == "indisponivel" and "APIConnectionError" in t.motivo
