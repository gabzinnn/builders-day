"""Chat "Pergunte aos dados" da Área da Prefeitura.

Como funciona (docs/prefeitura.md):
0. Pergunta livre: o agente (app/prefeitura/agente.py) pesquisa nos dados com ferramentas de leitura e responde em blocos.
   As 6 perguntas prontas continuam como atalho (análises abaixo). Sem chave ou se o agente falhar, cai no item 1.
1. A pergunta vira uma das análises somente leitura abaixo. Quem escolhe é o Claude (ferramenta `escolher_analise`,
   sem acesso a dado nenhum) ou, sem chave ou se ele falhar, um roteador por palavras.
2. A análise roda as consultas (consultar_eventos, consultar_decisoes, consultar_previsoes, agregar, comparar_periodos)
   e monta os blocos (texto, numero, grafico, tabela, mapa, fontes, acao). Nenhum número vem do modelo.
3. Verificação: cada bloco `numero` é recalculado por um caminho independente (contando direto no registro).
   Bateu, ganha o selo "verificado". Não bateu, a resposta sai sem o selo e a tela avisa.
4. Cada resposta é gravada para a auditoria (sem dado pessoal: a pergunta, a conclusão e quem perguntou).
"""
import collections
import unicodedata
import datetime as dt
import json
import os
import re
import traceback
import threading
import time
import uuid

from app.config import DATA_DIR
from app.entregas import selecionar
from app.eventos.regras import iso
from app.prefeitura.blocos import Acao, Consulta, Fonte, Fontes, Grafico, Mapa, Marcador, Numero, Ponto, Resposta, Serie, Tabela, Texto
from app.prefeitura.dados import NOME_TIPO, Dados, hora, ts

MODELO = os.getenv("MODELO_PREFEITURA")   # vazio: o padrão do provedor (app/llm.py)
FONTE_DADOS = Fonte(nome="GPS dos ônibus (SMTR, Prefeitura do Rio)", detalhe="Replay de um sábado gravado, com horário simulado")
FONTE_REGISTRO = Fonte(nome="Registro do No Ponto", detalhe="Eventos do detector, pareceres da IA e do revisor, decisões humanas")

PERGUNTAS = {
    "linhas_atrasadas": "Quais linhas mais atrasaram hoje e em qual trecho?",
    "comparar_sabados": "Compare hoje com os 3 últimos sábados.",
    "erros_previsao": "Onde a previsão errou mais e por quê?",
    "ocorrencias_recentes": "Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu?",
    "boletim": "Gere o boletim do dia para a imprensa.",
    "reforco": "Que linhas deveriam ganhar reforço amanhã?",
}
SEGUINTES = {
    "linhas_atrasadas": ["Que linhas deveriam ganhar reforço amanhã?", "Onde a previsão errou mais e por quê?"],
    "comparar_sabados": ["Quais linhas mais atrasaram hoje e em qual trecho?", "Gere o boletim do dia para a imprensa."],
    "erros_previsao": ["Quais linhas mais atrasaram hoje e em qual trecho?", "Compare hoje com os 3 últimos sábados."],
    "ocorrencias_recentes": ["Que linhas deveriam ganhar reforço amanhã?", "Gere o boletim do dia para a imprensa."],
    "boletim": ["Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu?", "Que linhas deveriam ganhar reforço amanhã?"],
    "mapa_ocorrencias": ["Mostre o mapa dos incidentes da Zona Oeste", "Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu?"],
    "reforco": ["Quais linhas mais atrasaram hoje e em qual trecho?", "Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu?"],
}


def _n(valor, unidade=""): return f"{valor:g}{unidade}" if isinstance(valor, (int, float)) else "sem dado"


# --- fatos recalculados por um caminho independente (contam direto no registro, sem passar pelas análises) ---
def _eventos_crus(d: Dados, desde=None):
    eventos, _ = selecionar(d.reg)
    return [e for e in eventos if ts(e["detectado_em"]) <= d.T + 1 and (desde is None or ts(e["detectado_em"]) >= desde)]


FATOS = {
    "ocorrencias_dia": lambda d: len(_eventos_crus(d)),
    "linhas_afetadas": lambda d: len({e["servico"] for e in _eventos_crus(d)}),
    "atrasos_e_buracos": lambda d: sum(e["tipo"] in ("atraso", "buraco") for e in _eventos_crus(d)),
    "ocorrencias_2h": lambda d: len(_eventos_crus(d, d.T - 7200)),
    "pendentes_2h": lambda d: sum(e["id_evento"] not in d.reg.decisoes for e in _eventos_crus(d, d.T - 7200)),
    "decisoes": lambda d: len(selecionar(d.reg)[1]),
    "ultima_hora": lambda d: len(_eventos_crus(d, d.T - 3600)),
    "hora_anterior": lambda d: len([e for e in _eventos_crus(d, d.T - 7200) if ts(e["detectado_em"]) < d.T - 3600]),
}


def verificar(blocos: list, d: Dados) -> bool:
    ok = True
    for b in blocos:
        if not isinstance(b, Numero) or b.chave not in FATOS: continue
        b.verificado = b.valor is not None and abs(float(FATOS[b.chave](d)) - b.valor) < 1e-6
        ok = ok and b.verificado
    return ok


# --- as seis análises ---
def linhas_atrasadas(d: Dados):
    oc = [o for o in d.ocorrencias() if o["tipo"] in ("atraso", "buraco")]
    consultas = [Consulta(ferramenta="consultar_eventos", parametros={"tipo": ["atraso", "buraco"], "periodo": "hoje"}, resumo=f"{len(oc)} ocorrências"),
                 Consulta(ferramenta="agregar", parametros={"por": "linha", "conta": "ocorrencias", "trecho": "ponto mais frequente"}, resumo="ranking por linha")]
    if not oc:
        return "Ainda não houve atraso nem buraco de intervalo detectado hoje.", [Numero(rotulo="Atrasos e buracos hoje", valor=0, chave="atrasos_e_buracos")], consultas
    por = collections.defaultdict(list)
    for o in oc: por[o["linha"]].append(o)
    rank = sorted(por.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:10]
    trecho = {l: collections.Counter(o["ponto"] for o in lista if o["ponto"]).most_common(1) for l, lista in rank}
    l0, lista0 = rank[0]
    concl = (f"A linha {l0} foi a que mais teve problema hoje: {len(lista0)} ocorrência(s) de atraso ou buraco"
             + (f", principalmente perto de {trecho[l0][0][0]}." if trecho[l0] else "."))
    blocos = [
        Numero(rotulo="Atrasos e buracos hoje", valor=len(oc), chave="atrasos_e_buracos"),
        Grafico(titulo="Ocorrências por linha (atraso e buraco)", forma="barras", unidade="ocorrências",
                series=[Serie(nome="Hoje", pontos=[Ponto(rotulo=l, valor=len(x)) for l, x in rank])],
                alt="Barras com as linhas que mais tiveram atraso ou buraco hoje: " + ", ".join(f"{l} com {len(x)}" for l, x in rank) + "."),
        Mapa(titulo="Onde aconteceu", alt=f"{sum(o['lat'] is not None for o in oc)} ocorrências no mapa; a tabela abaixo traz as mesmas informações.",
             marcadores=[Marcador(lat=o["lat"], lng=o["lng"], rotulo=f"{o['hora']} · linha {o['linha']} · {o['tipo_nome']} · {o['ponto']}") for o in oc if o["lat"] is not None][:200]),
        Tabela(titulo="Linhas e trechos", colunas=["Linha", "Ocorrências", "Trecho mais afetado", "Última"],
               linhas=[[l, len(x), trecho[l][0][0] if trecho[l] else "—", max(o["hora"] for o in x)] for l, x in rank]),
        Fontes(itens=[FONTE_REGISTRO, FONTE_DADOS]),
    ]
    return concl, blocos, consultas


def comparar_sabados(d: Dados):
    oc = d.ocorrencias()
    ult = sum(1 for o in oc if ts(o["detectado_em"]) >= d.T - 3600)
    ant = sum(1 for o in oc if d.T - 7200 <= ts(o["detectado_em"]) < d.T - 3600)
    var = round(100 * (ult - ant) / ant, 1) if ant else None
    consultas = [Consulta(ferramenta="comparar_periodos", parametros={"periodos": ["3 sábados anteriores"]}, resumo="sem dados: o servidor só guarda o sábado do replay"),
                 Consulta(ferramenta="comparar_periodos", parametros={"a": "hora anterior", "b": "última hora"}, resumo=f"{ant} → {ult} ocorrências")]
    concl = ("Não dá para comparar com os 3 últimos sábados: este servidor só tem o sábado do replay. "
             f"Dentro de hoje, a última hora teve {ult} ocorrência(s), contra {ant} na hora anterior"
             + (f" ({var:+g}%)." if var is not None else "."))
    blocos = [
        Texto(texto="Os outros sábados não estão carregados aqui. Para não inventar números, a comparação entre sábados fica vazia. "
                    "Abaixo, a comparação possível com os dados de hoje."),
        Numero(rotulo="Última hora", valor=ult, unidade="ocorrências", chave="ultima_hora", variacao_pct=var),
        Numero(rotulo="Hora anterior", valor=ant, unidade="ocorrências", chave="hora_anterior"),
        Grafico(titulo="Ocorrências por hora hoje", forma="linhas", unidade="ocorrências",
                series=[Serie(nome="Hoje", pontos=[Ponto(**p) for p in d.por_hora(oc)]),
                        Serie(nome="Média dos 3 sábados anteriores (sem dados)", pontos=[Ponto(rotulo=p["rotulo"], valor=None) for p in d.por_hora(oc)])],
                alt="Linha com as ocorrências por hora hoje: " + ", ".join(f"{p['rotulo']}: {p['valor']}" for p in d.por_hora(oc)) + ". A série dos sábados anteriores está vazia."),
        Fontes(itens=[FONTE_REGISTRO, FONTE_DADOS]),
    ]
    return concl, blocos, consultas


def erros_previsao(d: Dados):
    prec = d.precisao()
    consultas = [Consulta(ferramenta="consultar_previsoes", parametros={"previsao_feita": "10 min antes", "janela": "última hora", "amostra": prec["amostra"]},
                          resumo=f"{prec['amostra']} passagens comparadas")]
    if not prec["amostra"]:
        return ("Ainda não há passagens suficientes no replay para medir o erro da previsão. Tente de novo em alguns minutos.",
                [Texto(texto="A medida compara a previsão feita 10 minutos antes com a hora em que o ônibus passou de verdade.")], consultas)
    linhas = sorted(prec["por_linha"].items(), key=lambda kv: -kv[1]["erro_medio_s"])[:10]
    atrasos = collections.Counter(o["linha"] for o in d.ocorrencias(tipo="atraso"))
    consultas.append(Consulta(ferramenta="consultar_eventos", parametros={"tipo": "atraso"}, resumo=f"{sum(atrasos.values())} atrasos para explicar o erro"))
    pior = linhas[0]
    porque = (f"A linha {pior[0]} também teve {atrasos[pior[0]]} atraso(s) detectado(s): o ônibus andou mais devagar que o típico do trecho."
              if atrasos[pior[0]] else f"A linha {pior[0]} não teve atraso detectado; o erro vem de poucas passagens medidas ou de ônibus parados no ponto final.")
    concl = (f"No geral, {_n(prec['pct_dentro_2min'], '%')} das previsões feitas 10 min antes acertaram com folga de 2 minutos. "
             f"O maior erro médio foi na linha {pior[0]} ({round(pior[1]['erro_medio_s'] / 60, 1):g} min). {porque}")
    blocos = [
        Numero(rotulo="Previsões dentro de 2 min", valor=prec["pct_dentro_2min"], unidade="%", chave="precisao_2min"),
        Tabela(titulo="Linhas com maior erro médio", colunas=["Linha", "Passagens medidas", "Erro médio (min)", "Dentro de 2 min (%)", "Atrasos detectados"],
               linhas=[[l, v["amostra"], round(v["erro_medio_s"] / 60, 1), v["pct_dentro_2min"], atrasos[l]] for l, v in linhas]),
        Texto(texto="Como medimos: para cada passagem real de ônibus num ponto na última hora do replay, pedimos ao modelo a previsão "
                    "que ele teria dado 10 minutos antes e medimos a diferença. Amostra limitada para responder rápido."),
        Fontes(itens=[Fonte(nome="Modelo de previsão do No Ponto (Nível 1)", detalhe="backend/modelo/modelo-previsao.pkl"), FONTE_DADOS, FONTE_REGISTRO]),
    ]
    return concl, blocos, consultas


def ocorrencias_recentes(d: Dados):
    oc = list(reversed(d.ocorrencias(desde=d.T - 7200)))
    pend = [o for o in oc if not o["humano"]]
    consultas = [Consulta(ferramenta="consultar_eventos", parametros={"desde": "2 horas atrás (horário simulado)"}, resumo=f"{len(oc)} ocorrências"),
                 Consulta(ferramenta="consultar_decisoes", parametros={"ids": "das ocorrências acima"}, resumo=f"{len(oc) - len(pend)} com decisão humana")]
    if not oc:
        return "Nenhuma ocorrência nas últimas 2 horas do replay.", [Numero(rotulo="Ocorrências em 2 h", valor=0, chave="ocorrencias_2h")], consultas
    avisar = sum(o["ia"]["recomendacao"] == "avisar" for o in oc)
    concl = f"Nas últimas 2 horas foram {len(oc)} ocorrência(s). A IA sugeriu avisar o público em {avisar}; {len(pend)} ainda esperam decisão humana."
    rot = {"avisar": "avisar", "nao_avisar": "não avisar", None: "sem parecer"}
    blocos = [
        Numero(rotulo="Ocorrências em 2 h", valor=len(oc), chave="ocorrencias_2h"),
        Numero(rotulo="Esperando decisão humana", valor=len(pend), chave="pendentes_2h"),
        Tabela(titulo="Ocorrências e decisões", colunas=["Hora", "Linha", "Tipo", "IA", "Revisor", "Humano"],
               linhas=[[o["hora"], o["linha"], o["tipo_nome"], rot.get(o["ia"]["recomendacao"], "sem parecer"),
                        "—" if not o["revisor"] else ("concorda" if o["revisor"]["concorda"] else "discorda" if o["revisor"]["concorda"] is False else "não respondeu"),
                        (o["humano"] or {}).get("decisao") or "pendente"] for o in oc[:50]]),
        Acao(rotulo="Abrir a fila de triagem", acao="abrir_fila"),
        Fontes(itens=[FONTE_REGISTRO]),
    ]
    return concl, blocos, consultas


def texto_boletim(d: Dados) -> tuple[str, dict]:
    oc = d.ocorrencias()
    por_tipo = collections.Counter(o["tipo_nome"] for o in oc)
    linhas = collections.Counter(o["linha"] for o in oc).most_common(3)
    _, decisoes = selecionar(d.reg)
    avisos = sum(1 for x in decisoes if x["decisao_humana"] in ("aceitou", "ajustou"))
    dia = dt.datetime.fromtimestamp(d.T, dt.timezone(dt.timedelta(hours=-3))).strftime("%d/%m/%Y")
    numeros = {"ocorrencias_dia": len(oc), "linhas_afetadas": len({o["linha"] for o in oc}), "decisoes": len(decisoes), "avisos_publicados": avisos}
    texto = (f"BOLETIM DA MOBILIDADE · {dia} (replay, até {hora(d.horario)})\n\n"
             f"O monitoramento dos ônibus registrou {numeros['ocorrencias_dia']} ocorrência(s) em {numeros['linhas_afetadas']} linha(s). "
             + ("Por tipo: " + ", ".join(f"{n} {t.lower()}" for t, n in por_tipo.most_common()) + ". " if por_tipo else "")
             + (("As linhas com mais ocorrências foram " + ", ".join(f"{l} ({n})" for l, n in linhas) + ". ") if linhas else "")
             + f"A equipe de operação analisou {numeros['decisoes']} alerta(s) e publicou {avisos} aviso(s) ao passageiro. "
             "Cada alerta foi avaliado por uma IA, revisado por um segundo modelo e decidido por uma pessoa.\n\n"
             "Fonte: GPS dos ônibus (SMTR, Prefeitura do Rio de Janeiro), processado pelo No Ponto. Protótipo; não é comunicado oficial.")
    return texto, numeros


def boletim(d: Dados):
    texto, numeros = texto_boletim(d)
    consultas = [Consulta(ferramenta="agregar", parametros={"por": ["tipo", "linha"], "periodo": "hoje"}, resumo=f"{numeros['ocorrencias_dia']} ocorrências"),
                 Consulta(ferramenta="consultar_decisoes", parametros={"periodo": "hoje"}, resumo=f"{numeros['decisoes']} decisões")]
    blocos = [Numero(rotulo="Ocorrências", valor=numeros["ocorrencias_dia"], chave="ocorrencias_dia"),
              Numero(rotulo="Linhas afetadas", valor=numeros["linhas_afetadas"], chave="linhas_afetadas"),
              Numero(rotulo="Alertas decididos", valor=numeros["decisoes"], chave="decisoes"),
              Texto(texto=texto, formato="boletim"),
              Acao(rotulo="Exportar o boletim", acao="exportar_boletim"),
              Fontes(itens=[FONTE_REGISTRO, FONTE_DADOS])]
    return "Boletim do dia pronto, com os números conferidos no registro.", blocos, consultas


def reforco(d: Dados):
    rank = d.ranking_reforco()[:10]
    consultas = [Consulta(ferramenta="consultar_eventos", parametros={"periodo": "hoje", "tipos": ["buraco", "atraso", "comboio"]}, resumo=f"{len(rank)} linhas com problema"),
                 Consulta(ferramenta="agregar", parametros={"pontuacao": "2×buraco + 1×atraso + 0,5×comboio"}, resumo="ranking de reforço")]
    if not rank:
        return "Nenhuma linha teve buraco, atraso ou comboio hoje: não há reforço a recomendar com estes dados.", [Fontes(itens=[FONTE_REGISTRO])], consultas
    top = rank[0]
    concl = (f"A linha {top['linha']} é a primeira candidata a reforço amanhã: {top['buracos']} buraco(s) de intervalo e {top['atrasos']} atraso(s) hoje. "
             "É uma sugestão a partir de um único sábado: confira com a programação antes de mudar a frota.")
    blocos = [
        Grafico(titulo="Pontuação de reforço por linha", forma="barras", unidade="pontos",
                series=[Serie(nome="Pontuação", pontos=[Ponto(rotulo=r["linha"], valor=r["pontuacao"]) for r in rank])],
                alt="Barras com a pontuação de reforço: " + ", ".join(f"linha {r['linha']} com {r['pontuacao']:g}" for r in rank) + "."),
        Tabela(titulo="Ranking", colunas=["Linha", "Buracos", "Atrasos", "Comboios", "Pontuação"],
               linhas=[[r["linha"], r["buracos"], r["atrasos"], r["comboios"], r["pontuacao"]] for r in rank]),
        Texto(texto="Recomendação: reforçar as três primeiras linhas no horário em que os buracos aconteceram e acompanhar o intervalo no detector. "
                    "Pontuação = 2 por buraco de intervalo + 1 por atraso + 0,5 por comboio."),
        Acao(rotulo="Ver as ocorrências destas linhas", acao="abrir_ocorrencias", alvo=top["linha"]),
        Fontes(itens=[FONTE_REGISTRO, FONTE_DADOS]),
    ]
    return concl, blocos, consultas


def mapa_ocorrencias(d: Dados, zona: str | None = None):
    """Mapa das ocorrências do replay (todas ou de uma zona). "Incidente", "problema" e "alerta" caem aqui."""
    from app.prefeitura.agente import zona as zona_de
    oc = [o for o in d.ocorrencias() if o["lat"] is not None and (not zona or zona_de(o["lat"], o["lng"]) == zona)]
    onde = f" na {zona}" if zona else ""
    consultas = [Consulta(ferramenta="consultar_eventos", parametros={"zona": zona or "todas"}, resumo=f"{len(oc)} ocorrências com local")]
    if not oc:
        return f"Não há ocorrências com local{onde} até agora no replay.", [Fontes(itens=[FONTE_REGISTRO])], consultas
    blocos = [Texto(texto=f"{len(oc)} ocorrência(s){onde}, pela posição do ponto (zona aproximada)."),
              Mapa(titulo=f"Ocorrências{onde}", alt=f"{len(oc)} ocorrências no mapa{onde}",
                   marcadores=[Marcador(lat=o["lat"], lng=o["lng"], rotulo=f"{o['hora']} · linha {o['linha']} · {o['tipo_nome']} · {o['ponto']}"[:160]) for o in oc[-200:]]),
              Fontes(itens=[FONTE_REGISTRO])]
    return f"Foram {len(oc)} ocorrência(s) com local{onde} até agora no replay.", blocos, consultas


ANALISES = {"linhas_atrasadas": linhas_atrasadas, "comparar_sabados": comparar_sabados, "erros_previsao": erros_previsao,
            "ocorrencias_recentes": ocorrencias_recentes, "mapa_ocorrencias": mapa_ocorrencias, "boletim": boletim, "reforco": reforco}
FATOS["precisao_2min"] = lambda d: d.precisao()["pct_dentro_2min"]


# --- roteamento ---
PALAVRAS = [("mapa", "mapa_ocorrencias"), ("incident", "mapa_ocorrencias"), ("problema", "mapa_ocorrencias"), ("alerta", "mapa_ocorrencias"),
            ("zona", "mapa_ocorrencias"), ("boletim", "boletim"), ("imprensa", "boletim"), ("refor", "reforco"), ("amanh", "reforco"), ("previs", "erros_previsao"),
            ("errou", "erros_previsao"), ("sábado", "comparar_sabados"), ("sabado", "comparar_sabados"), ("compar", "comparar_sabados"),
            ("2 horas", "ocorrencias_recentes"), ("decidiu", "ocorrencias_recentes"), ("recente", "ocorrencias_recentes"),
            ("ocorr", "ocorrencias_recentes"), ("atras", "linhas_atrasadas"), ("trecho", "linhas_atrasadas")]


def zona_da_pergunta(pergunta: str) -> str | None:
    from app.prefeitura.agente import ZONAS
    p = unicodedata.normalize("NFD", pergunta.lower()).encode("ascii", "ignore").decode()
    return next((z for z in ZONAS[:5] if unicodedata.normalize("NFD", z.lower()).encode("ascii", "ignore").decode() in p), None)


def por_palavras(pergunta: str) -> str | None:
    p = pergunta.lower()
    return next((a for palavra, a in PALAVRAS if palavra in p), None)


def pelo_modelo(pergunta: str) -> str | None:
    """O Claude só escolhe a análise (enum). Não vê dado nenhum e não escreve número nem HTML."""
    from app import llm
    if llm.motivo_indisponivel(): return None
    try:
        r = llm.cliente(timeout=15.0).messages.create(
            model=MODELO or llm.modelo("prefeitura"), max_tokens=200,
            system="Você escolhe qual análise de dados de ônibus do Rio responde à pergunta do gestor da Prefeitura. Se nenhuma servir, escolha 'nenhuma'.",
            tools=[{"name": "escolher_analise", "description": "Escolhe a análise que responde à pergunta.",
                    "input_schema": {"type": "object", "properties": {"analise": {"type": "string", "enum": [*ANALISES, "nenhuma"]}}, "required": ["analise"]}}],
            tool_choice={"type": "tool", "name": "escolher_analise"}, messages=[{"role": "user", "content": pergunta[:500]}])
        escolha = next(b.input.get("analise") for b in r.content if b.type == "tool_use")
        return escolha if escolha in ANALISES else "nenhuma"
    except Exception as e:
        print("prefeitura: roteamento pelo modelo falhou, usando palavras:", repr(e)[:200])
        return None



_HOJE = [(re.compile(r"\breplay de hoje\b"), "replay do sábado gravado"), (re.compile(r"\bde hoje\b"), "do sábado gravado"),
         (re.compile(r"\bDe hoje\b"), "Do sábado gravado"), (re.compile(r"\bhoje\b"), "no sábado gravado"),
         (re.compile(r"\bHoje\b"), "Sábado gravado")]


def sem_hoje(texto: str) -> str:
    """No replay os dados são de um sábado gravado, não de hoje: nenhum texto da resposta pode dizer "hoje"."""
    for padrao, troca in _HOJE: texto = padrao.sub(troca, texto)
    return texto


def _replay_sem_hoje(r: Resposta) -> Resposta:
    if r.modo != "replay": return r
    r.conclusao = sem_hoje(r.conclusao)
    for b in r.blocos:
        for campo in ("texto", "titulo", "alt", "rotulo"):
            if isinstance(getattr(b, campo, None), str): setattr(b, campo, sem_hoje(getattr(b, campo)))
        for serie in getattr(b, "series", None) or []: serie.nome = sem_hoje(serie.nome)
    return r

class Auditoria:
    """Cada resposta do chat, em arquivo (uma linha JSON) e na memória. Sem dado pessoal de passageiro."""
    def __init__(self, pasta: str | None = None):
        self.pasta = pasta or os.path.join(DATA_DIR, "registro")
        os.makedirs(self.pasta, exist_ok=True)
        self._trava, self.itens = threading.Lock(), []
        arq = os.path.join(self.pasta, "chat.jsonl")
        if os.path.exists(arq):
            with open(arq, encoding="utf-8") as f: self.itens = [json.loads(l) for l in f if l.strip()][-500:]

    def gravar(self, item: dict):
        with self._trava:
            self.itens = (self.itens + [item])[-500:]
            with open(os.path.join(self.pasta, "chat.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(item, ensure_ascii=False) + "\n")


def responder(pergunta: str, d: Dados, auditoria: Auditoria | None = None, quem: str = "", usar_modelo: bool = True) -> Resposta:
    analise = next((a for a, texto in PERGUNTAS.items() if texto == pergunta.strip()), None)
    roteamento, uso = "pronta", None
    if analise is None and usar_modelo:
        # Pergunta livre: o agente pesquisa nos dados com ferramentas de leitura (app/prefeitura/agente.py).
        from app.prefeitura import agente
        try:
            res = agente.perguntar(pergunta, d)
            if res is not None:
                r = Resposta(id=uuid.uuid4().hex[:12], pergunta=pergunta[:500], criado_em=iso(time.time()), modo=d.modo, horario_dos_dados=d.horario,
                             conclusao=res["conclusao"], blocos=res["blocos"], consultas=res["consultas"], sugestoes=res["sugestoes"] or SEGUINTES["boletim"],
                             verificado=res["verificado"], roteamento="agente", modelo_ia=str(res["uso"].get("modelo") or ""))
                _replay_sem_hoje(r)
                _auditar(auditoria, r, quem, res["uso"])
                return r
        except Exception as e:   # nunca 500: cai no roteador antigo e registra só o tipo do erro (sem dados)
            print("prefeitura: agente quebrou, usando o roteador:", type(e).__name__, str(e)[:200])
            traceback.print_exc(limit=4)
    if analise is None:
        analise, roteamento = (pelo_modelo(pergunta) if usar_modelo else None), "modelo"
        if analise is None: analise, roteamento = por_palavras(pergunta), "palavras"
    if analise in ANALISES:
        conclusao, blocos, consultas = mapa_ocorrencias(d, zona_da_pergunta(pergunta)) if analise == "mapa_ocorrencias" else ANALISES[analise](d)
        sugestoes = SEGUINTES[analise]
    else:
        # Em vez de recusar seco, pergunta ao humano o que ele quis dizer (opções clicáveis).
        conclusao = "Não tenho certeza do que você quer ver. Qual destas opções chega mais perto? Ou reescreva a pergunta falando de atrasos, ocorrências, previsão, boletim ou reforço."
        blocos, consultas, sugestoes = [], [], ["Mostre o mapa das ocorrências", PERGUNTAS["linhas_atrasadas"], PERGUNTAS["ocorrencias_recentes"], PERGUNTAS["boletim"]]
    verificado = verificar(blocos, d) if any(isinstance(b, Numero) for b in blocos) else True
    r = Resposta(id=uuid.uuid4().hex[:12], pergunta=pergunta[:500], criado_em=iso(time.time()), modo=d.modo, horario_dos_dados=d.horario,
                 conclusao=conclusao, blocos=blocos, consultas=consultas, sugestoes=sugestoes[:4], verificado=verificado, roteamento=roteamento)
    _replay_sem_hoje(r)
    _auditar(auditoria, r, quem, uso)
    return r


def _auditar(auditoria: Auditoria | None, r: Resposta, quem: str, uso: dict | None):
    if auditoria:
        auditoria.gravar({"id": r.id, "criado_em": r.criado_em, "pergunta": r.pergunta, "conclusao": r.conclusao, "verificado": r.verificado,
                          "roteamento": r.roteamento, "modo": r.modo, "consultas": [c.model_dump() for c in r.consultas], "quem": quem,
                          **({"uso": uso} if uso else {})})
