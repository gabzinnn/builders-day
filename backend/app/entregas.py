"""eventos.csv, decisoes.csv (colunas oficiais exatas, docs/desafio/modelos-de-entrega/) e a concordância
entre a IA e a operadora. Usado pelo script scripts/exportar_csvs.py e pelas rotas do operador.
Eventos do modo caos são demonstração: ficam fora das entregas e da concordância.
"""
import collections
import csv
import io

EVENTOS = ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id", "descricao", "evidencia",
           "confianca", "modelo_detector"]
DECISOES = ["id_evento", "avaliado_em", "modelo_triagem", "confianca_triagem", "recomendacao", "texto_sugerido",
            "justificativa", "decisao_humana", "operador", "decidido_em", "texto_final"]


def selecionar(reg) -> tuple[list[dict], list[dict]]:
    """(eventos, decisões) que entram nas entregas, em ordem de horário."""
    # Cada deploy reinicia o replay e detecta o mesmo evento de novo com outro id: fica uma cópia por evento,
    # de preferência a que tem decisão humana, depois a que a IA triou.
    unicos = {}
    for e in (e for e in reg.eventos.values() if not e.get("caos")):
        chave = tuple(e.get(c, "") for c in ("detectado_em", "tipo", "servico", "id_veiculo", "stop_id"))
        nota = (e["id_evento"] in reg.decisoes, (reg.triagens.get(e["id_evento"]) or {}).get("situacao") == "ok")
        if chave not in unicos or nota > unicos[chave][0]: unicos[chave] = (nota, e)
    eventos = sorted((e for _, e in unicos.values()), key=lambda e: e["detectado_em"])
    validos = {e["id_evento"] for e in eventos}
    decisoes = sorted((d for d in reg.decisoes.values() if d["id_evento"] in validos), key=lambda d: d["decidido_em"])
    return eventos, decisoes


def csv_texto(colunas: list[str], linhas: list[dict]) -> str:
    saida = io.StringIO()
    w = csv.DictWriter(saida, fieldnames=colunas, extrasaction="ignore", lineterminator="\n")
    w.writeheader(); w.writerows(linhas)
    return saida.getvalue()


def _pct(a, b): return round(100 * a / b, 1) if b else None


def concordancia(reg) -> dict:
    """Quanto a operadora concordou com a IA, nas decisões das entregas que tiveram parecer da triagem.
    estrita = aceitou sem mudar nada (a meta da Prefeitura é 85%).
    na_recomendacao = concordou em avisar ou não avisar, mesmo ajustando o texto."""
    eventos, decisoes = selecionar(reg)
    tipo = {e["id_evento"]: e["tipo"] for e in eventos}
    com_parecer, sem_parecer = [], 0
    for d in decisoes:
        if d.get("recomendacao") in ("avisar", "nao_avisar"): com_parecer.append(d)
        else: sem_parecer += 1

    def concordou(d):
        return d["decisao_humana"] == "aceitou" or (d["decisao_humana"] == "ajustou" and d["recomendacao"] == "avisar")

    por_tipo = collections.defaultdict(list)
    for d in com_parecer: por_tipo[tipo[d["id_evento"]]].append(d)

    revisor_contra = []
    for d in com_parecer:
        rev = (reg.triagens.get(d["id_evento"]) or {}).get("revisao") or {}
        if rev.get("situacao") == "ok" and rev.get("concorda") is False: revisor_contra.append(d)

    return {
        "decisoes": len(decisoes), "com_parecer_da_ia": len(com_parecer), "sem_parecer_da_ia": sem_parecer,
        "aceitou": sum(d["decisao_humana"] == "aceitou" for d in com_parecer),
        "ajustou": sum(d["decisao_humana"] == "ajustou" for d in com_parecer),
        "rejeitou": sum(d["decisao_humana"] == "rejeitou" for d in com_parecer),
        "concordancia_estrita_pct": _pct(sum(d["decisao_humana"] == "aceitou" for d in com_parecer), len(com_parecer)),
        "concordancia_na_recomendacao_pct": _pct(sum(concordou(d) for d in com_parecer), len(com_parecer)),
        "meta_prefeitura_pct": 85,
        "por_tipo": {t: {"decisoes": len(ds), "concordancia_estrita_pct": _pct(sum(d["decisao_humana"] == "aceitou" for d in ds), len(ds))}
                     for t, ds in sorted(por_tipo.items())},
        "revisor_discordou": len(revisor_contra),
        "operadora_deu_razao_ao_revisor": sum(d["decisao_humana"] != "aceitou" for d in revisor_contra),
    }
