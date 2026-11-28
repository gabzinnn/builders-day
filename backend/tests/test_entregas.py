"""Contas da concordância IA × operadora e exclusão do modo caos."""
from app.entregas import concordancia, selecionar
from app.registro import Registro


def registro(tmp_path, casos):
    reg = Registro(str(tmp_path / "reg"))
    for i, (tipo, recomendacao, decisao, caos, revisor_contra) in enumerate(casos):
        eid = f"ev-{i}"
        reg.salvar_evento({"id_evento": eid, "detectado_em": f"2026-01-03T13:{i:02d}:00Z", "tipo": tipo, **({"caos": True} if caos else {})})
        reg.salvar_triagem({"id_evento": eid, "revisao": {"situacao": "ok", "concorda": not revisor_contra}})
        reg.salvar_decisao({"id_evento": eid, "recomendacao": recomendacao, "decisao_humana": decisao,
                            "decidido_em": f"2026-01-03T13:{i:02d}:30Z"})
    return reg


def test_concordancia_estrita_e_na_recomendacao(tmp_path):
    reg = registro(tmp_path, [
        ("buraco", "avisar", "aceitou", False, False),
        ("buraco", "avisar", "ajustou", False, False),       # concorda em avisar, mudou o texto
        ("comboio", "nao_avisar", "aceitou", False, False),
        ("comboio", "nao_avisar", "ajustou", False, True),    # IA não queria avisar, operadora avisou: discordou
        ("desvio", "avisar", "rejeitou", False, True),        # revisor contra e a operadora deu razão a ele
        ("buraco", "", "aceitou", False, False),              # sem parecer da IA (indisponível): fora da conta
        ("buraco", "avisar", "rejeitou", True, False),        # modo caos: fora de tudo
    ])
    c = concordancia(reg)
    assert (c["decisoes"], c["com_parecer_da_ia"], c["sem_parecer_da_ia"]) == (6, 5, 1)
    assert c["concordancia_estrita_pct"] == 40.0 and c["concordancia_na_recomendacao_pct"] == 60.0
    assert c["por_tipo"]["buraco"]["decisoes"] == 2 and c["por_tipo"]["comboio"]["concordancia_estrita_pct"] == 50.0
    assert (c["revisor_discordou"], c["operadora_deu_razao_ao_revisor"]) == (2, 2)
    eventos, decisoes = selecionar(reg)
    assert len(eventos) == 6 and all(not e.get("caos") for e in eventos)


def test_sem_decisoes_nao_quebra(tmp_path):
    c = concordancia(Registro(str(tmp_path / "vazio")))
    assert c["decisoes"] == 0 and c["concordancia_estrita_pct"] is None


def test_evento_repetido_entre_deploys_sai_uma_vez(tmp_path):
    """Cada deploy reinicia o replay e detecta o mesmo evento com outro id: fica a cópia com decisão."""
    reg = Registro(str(tmp_path / "reg"))
    base = {"detectado_em": "2026-01-03T13:15:01Z", "tipo": "comboio", "servico": "457", "id_veiculo": "SA-1", "stop_id": "P1"}
    for eid in ("a-v1-ev-0002", "b-v1-ev-0002", "c-v1-ev-0003"): reg.salvar_evento(base | {"id_evento": eid})
    reg.salvar_triagem({"id_evento": "b-v1-ev-0002", "situacao": "ok"})
    reg.salvar_decisao({"id_evento": "c-v1-ev-0003", "decisao_humana": "aceitou", "decidido_em": "2026-01-03T13:16:00Z"})
    reg.salvar_evento(base | {"id_evento": "d-v1-ev-0009", "servico": "483"})   # outra linha: outro evento
    eventos, decisoes = selecionar(reg)
    assert sorted(e["id_evento"] for e in eventos) == ["c-v1-ev-0003", "d-v1-ev-0009"]
    assert [d["id_evento"] for d in decisoes] == ["c-v1-ev-0003"]
