"""Revisor com cliente falso: discordância forte chama o humano; concordância não muda nada."""
import json
from types import SimpleNamespace as NS

import anthropic

from app.triagem import revisor
from app.triagem.modelos import Parecer
from tests.test_triagem import EVENTO, ClienteFalso, FontesTeste, chamada, usa


def parecer():
    return Parecer(confianca_triagem=0.8, recomendacao="avisar", nivel_comunicacao="aviso_ativo",
                   texto_sugerido="Linha 371 com intervalo maior que o normal.", justificativa="teste",
                   acao_operacional="nenhuma", precisa_olho_humano=False)


def resposta(concorda, forca):
    texto = json.dumps({"concorda": concorda, "forca": forca, "argumento": "GPS do último ônibus tem 8 min."})
    return NS(stop_reason="end_turn", model="claude-haiku-5-5", content=[NS(type="text", text=texto)])


def test_discordancia_forte_chama_o_humano():
    cliente = ClienteFalso([usa(chamada("qualidade_gps", {"id_veiculo": "SA-00412"})), resposta(False, 0.8)])
    p = parecer()
    r = revisor.revisar(EVENTO, p, FontesTeste(), cliente=cliente)
    revisor.aplicar(p, r)
    assert r.situacao == "ok" and r.concorda is False and r.modelo_revisor == "claude-haiku-5-5"
    assert [x.ferramenta for x in r.passos] == ["qualidade_gps"]
    assert p.precisa_olho_humano
    assert cliente.pedidos[0]["model"] == revisor.MODELO_REVISOR != "claude-sonnet-5-5"   # outro modelo


def test_concordancia_ou_discordancia_fraca_nao_mexe():
    for concorda, forca in ((True, 0.0), (False, 0.3)):
        p = parecer()
        revisor.aplicar(p, revisor.revisar(EVENTO, p, FontesTeste(), cliente=ClienteFalso([resposta(concorda, forca)])))
        assert not p.precisa_olho_humano


def test_revisor_fora_do_ar_nao_derruba_a_triagem():
    p = parecer()
    r = revisor.revisar(EVENTO, p, FontesTeste(), cliente=ClienteFalso([anthropic.APIConnectionError(request=None)]))
    revisor.aplicar(p, r)
    assert r.situacao == "indisponivel" and not p.precisa_olho_humano
