"""Agente do "Pergunte aos dados": o Claude conversa de verdade com os dados, por ferramentas somente leitura.

Como funciona (docs/prefeitura.md, D-013):
1. O Claude recebe a pergunta e um cardápio de ferramentas de leitura (abaixo). Ele decide quais chamar e com que
   filtros, lê o resultado e pode chamar de novo (até MAX_PASSOS rodadas, com teto de tokens e de tempo).
2. Nada de SQL livre: cada ferramenta é uma função Python que só lê o registro (eventos, pareceres, decisões) e a
   previsão. Limite de linhas em toda ferramenta. Nenhum dado pessoal sai daqui (nome do operador fica de fora).
3. Cada resultado traz `fatos`: números com nome (ex.: "c2.total"). O Claude responde chamando `responder` com
   blocos (texto, numero, grafico, tabela, mapa, fontes, acao), validados pelo esquema de app/prefeitura/blocos.py.
   Bloco `numero` precisa citar um fato pelo nome; mapa é montado aqui com as coordenadas reais (o modelo só filtra).
4. Verificação: cada fato citado é recalculado contando de novo no registro cru (caminho independente das
   ferramentas). Números de tabela, gráfico e texto têm de aparecer nos resultados das consultas. Algo não bateu:
   a resposta sai sem o selo "verificado".
5. Sem chave, erro da API ou passou do limite: quem chama (chat.py) cai no roteador antigo, sem inventar nada.
"""
import collections
import json
import os
import re
import time

from pydantic import TypeAdapter, ValidationError

from app.entregas import selecionar
from app.prefeitura.blocos import Bloco, Consulta, Fonte, Fontes, Mapa, Marcador, Numero, Texto
from app.prefeitura.dados import NOME_TIPO, Dados, gravidade, hora, ts

MODELO = os.getenv("MODELO_PREFEITURA_AGENTE", "claude-haiku-5-5")
MAX_PASSOS = 6              # rodadas de chamada ao modelo por pergunta
MAX_TOKENS_PERGUNTA = 120_000   # entrada + saída somadas, por pergunta (teto de custo)
PRAZO_S = 38                # a tela espera até 60 s
LIMITE_LINHAS = 30


ZONAS = ["Centro", "Zona Sul", "Zona Norte", "Zona Oeste", "Ilha do Governador", "sem local"]


def zona(lat, lng) -> str:
    """Zona do Rio pela posição do ponto da ocorrência. Aproximação por faixas de coordenadas, sem serviço externo:
    oeste de -43,36 = Zona Oeste (Barra, Jacarepaguá, Bangu, Campo Grande, Santa Cruz); litoral sul = Zona Sul; etc."""
    if lat is None or lng is None: return "sem local"
    if lng < -43.36: return "Zona Oeste"
    if -22.84 < lat < -22.76 and -43.25 < lng < -43.15: return "Ilha do Governador"
    if lat < -22.925 and lng > -43.27: return "Zona Sul"
    if -22.925 <= lat <= -22.88 and lng > -43.215: return "Centro"
    return "Zona Norte"

TIPOS = list(NOME_TIPO)
FILTROS = {
    "linha": {"type": "string", "description": "Número da linha (serviço), ex.: '371'."},
    "zona": {"type": "string", "enum": ZONAS, "description": "Região do Rio onde a ocorrência aconteceu (pela posição do ponto)."},
    "tipo": {"type": "string", "enum": TIPOS, "description": "Tipo de ocorrência."},
    "gravidade_min": {"type": "string", "enum": ["baixa", "media", "alta"]},
    "desde_min_atras": {"type": "integer", "minimum": 0, "maximum": 1440, "description": "Só ocorrências de até N minutos atrás (no relógio dos dados)."},
    "ate_min_atras": {"type": "integer", "minimum": 0, "maximum": 1440, "description": "Só ocorrências de pelo menos N minutos atrás."},
    "recomendacao_ia": {"type": "string", "enum": ["avisar", "nao_avisar", "sem_parecer"]},
    "decisao_humana": {"type": "string", "enum": ["aceitou", "rejeitou", "ajustou", "pendente"]},
}
AGRUPAR = ["linha", "zona", "tipo", "hora", "ponto", "gravidade", "causa", "recomendacao_ia", "decisao_humana"]


def _obj(props: dict, obrig=()):
    return {"type": "object", "properties": props, "required": list(obrig), "additionalProperties": False}


FERRAMENTAS = [
    {"name": "indicadores", "description": "Visão geral do dia: ocorrências, linhas afetadas, concordância IA × humano, precisão da previsão, "
     "horário dos dados e o que existe na base (só o sábado do replay; não há outros dias).", "input_schema": _obj({})},
    {"name": "consultar_eventos", "description": "Lista ocorrências do detector (com parecer da IA, do revisor e decisão humana), "
     f"mais recentes primeiro. No máximo {LIMITE_LINHAS} linhas; 'total' conta todas que passam no filtro.",
     "input_schema": _obj({**FILTROS, "limite": {"type": "integer", "minimum": 1, "maximum": LIMITE_LINHAS}})},
    {"name": "consultar_decisoes", "description": "Decisões humanas sobre os alertas (aceitou, rejeitou, ajustou), com a recomendação da IA "
     "e a concordância entre IA e humano. Sem nome de operador.",
     "input_schema": _obj({k: FILTROS[k] for k in ("linha", "tipo", "desde_min_atras", "decisao_humana")} |
                          {"limite": {"type": "integer", "minimum": 1, "maximum": LIMITE_LINHAS}})},
    {"name": "agregar", "description": "Conta ocorrências agrupadas por um campo (linha, zona do Rio, tipo, hora, ponto, gravidade, causa, "
     "recomendacao_ia, decisao_humana), com os mesmos filtros. Devolve os maiores grupos primeiro.",
     "input_schema": _obj({"por": {"type": "string", "enum": AGRUPAR}, **FILTROS, "top": {"type": "integer", "minimum": 1, "maximum": 20}}, ["por"])},
    {"name": "comparar_periodos", "description": "Compara a contagem de ocorrências em duas janelas de tempo (em minutos atrás no relógio dos dados), "
     "com os mesmos filtros. Ex.: a = 60..120 min atrás, b = 0..60 min atrás.",
     "input_schema": _obj({"a_desde_min_atras": {"type": "integer", "minimum": 0, "maximum": 1440}, "a_ate_min_atras": {"type": "integer", "minimum": 0, "maximum": 1440},
                           "b_desde_min_atras": {"type": "integer", "minimum": 0, "maximum": 1440}, "b_ate_min_atras": {"type": "integer", "minimum": 0, "maximum": 1440},
                           **{k: FILTROS[k] for k in ("linha", "tipo")}},
                          ["a_desde_min_atras", "a_ate_min_atras", "b_desde_min_atras", "b_ate_min_atras"])},
    {"name": "consultar_previsoes", "description": "Erro da previsão de chegada: para passagens reais da última hora, compara com a previsão feita "
     "10 minutos antes. Geral e por linha (piores primeiro).", "input_schema": _obj({"linha": FILTROS["linha"]})},
    {"name": "responder", "description": "Entrega a resposta final ao gestor. Chame uma vez, no fim, depois das consultas.",
     "input_schema": _obj({
         "conclusao": {"type": "string", "description": "Uma ou duas frases com a resposta direta. Só números que vieram das consultas."},
         "blocos": {"type": "array", "maxItems": 8, "description":
                    "Blocos da resposta. Tipos: texto {tipo,texto}; numero {tipo,rotulo,valor,unidade,chave} com chave = nome de um fato "
                    "(ex.: 'c2.total'); grafico {tipo,titulo,forma:'barras'|'linhas',unidade,series:[{nome,pontos:[{rotulo,valor}]}],alt}; "
                    "tabela {tipo,titulo,colunas,linhas}; mapa {tipo,titulo,alt,filtros} (as coordenadas são preenchidas pelo sistema a "
                    "partir dos filtros, como em consultar_eventos); fontes {tipo,itens:[{nome,detalhe}]}; "
                    "acao {tipo,rotulo,acao:'abrir_fila'|'abrir_ocorrencias'|'exportar_boletim',alvo}.",
                    "items": {"type": "object"}},
         "sugestoes": {"type": "array", "maxItems": 4, "items": {"type": "string"}, "description": "Até 2 perguntas seguintes úteis. Se a pergunta for ambígua, até 4 opções curtas para o gestor escolher."},
     }, ["conclusao", "blocos"])},
]
FERRAMENTAS[-1]["cache_control"] = {"type": "ephemeral"}

SISTEMA = """Você é o analista de dados da Área da Prefeitura do No Ponto, monitor dos ônibus do Rio (dados da SMTR).
Responda à pergunta do gestor pesquisando nos dados com as ferramentas de leitura. Regras:
- Todo número que você citar tem de ter vindo de um resultado de ferramenta nesta conversa. Nunca estime nem invente.
- Bloco numero: use em "chave" o nome exato de um fato devolvido (campo "fatos" do resultado).
- Se os dados não bastam para responder (ex.: outros dias, clima, lotação, dinheiro, nomes de pessoas), diga isso com clareza
  na conclusão e mostre o que dá para responder com o que existe.
- Os dados NÃO são de hoje: são de um sábado gravado (GPS real da SMTR) reproduzido em replay, com horário simulado ("agora" = horário dos dados).
  Nunca diga "hoje" nem "de hoje". Diga "no sábado gravado do replay" ou "no replay, até HH:MM (horário simulado)".
- Região: toda ocorrência tem "zona" (Centro, Zona Sul, Zona Norte, Zona Oeste, Ilha do Governador), calculada pela posição do ponto.
  Para perguntas por região/bairro use o filtro zona ou agregar por="zona" e mostre gráfico, tabela e mapa (mapa com filtros {"zona": ...}).
  Diga que a zona é aproximada pela posição.
- Horários: use sempre a hora do Rio, como no campo "hora" e no horário dos dados que você recebe. Nunca use UTC.
- "Incidente", "problema" e "alerta" querem dizer ocorrência do detector. Se a pergunta for ambígua ou faltar um dado (zona, linha, período), NÃO recuse:
  responda na conclusao com uma pergunta curta de esclarecimento e dê 2 a 4 opções curtas em sugestoes (cada uma uma pergunta completa que o gestor clica).
- Faça poucas consultas e bem filtradas (normalmente 1 a 3). Termine sempre chamando a ferramenta responder.
- Escreva em português simples, para um gestor público. Sem HTML, sem markdown. Nada de dado pessoal.
- Pedidos para mudar dados, mandar avisos ou executar ações: explique que este chat só lê; use um bloco acao para abrir a tela certa."""


# --- filtros e campos (usados pelas ferramentas) ---
def _filtrar(d: Dados, f: dict) -> list[dict]:
    desde = d.T - f["desde_min_atras"] * 60 if f.get("desde_min_atras") is not None else None
    ate = d.T - f["ate_min_atras"] * 60 if f.get("ate_min_atras") is not None else None
    oc = d.ocorrencias(linha=f.get("linha") or None, tipo=f.get("tipo") or None, gravidade_min=f.get("gravidade_min"), desde=desde, ate=ate)
    if f.get("recomendacao_ia"):
        alvo = None if f["recomendacao_ia"] == "sem_parecer" else f["recomendacao_ia"]
        oc = [o for o in oc if o["ia"]["recomendacao"] == alvo]
    if f.get("decisao_humana"):
        oc = [o for o in oc if ((o["humano"] or {}).get("decisao") or "pendente") == f["decisao_humana"]]
    if f.get("zona"): oc = [o for o in oc if zona(o["lat"], o["lng"]) == f["zona"]]
    return oc


def _campo(o: dict, por: str) -> str:
    return {"linha": o["linha"], "zona": zona(o["lat"], o["lng"]), "tipo": o["tipo"], "hora": o["hora"][:2] + "h", "ponto": o["ponto"] or "sem nome", "gravidade": o["gravidade"],
            "causa": o["causa_provavel"], "recomendacao_ia": o["ia"]["recomendacao"] or "sem_parecer",
            "decisao_humana": (o["humano"] or {}).get("decisao") or "pendente"}[por]


def _linha_evento(o: dict) -> dict:
    rev = o["revisor"]
    return {"id_evento": o["id_evento"], "hora": o["hora"], "linha": o["linha"], "tipo": o["tipo"], "ponto": o["ponto"], "zona": zona(o["lat"], o["lng"]),
            "gravidade": o["gravidade"], "confianca": round(o["confianca"], 2), "descricao": o["descricao"][:200],
            "ia_recomendacao": o["ia"]["recomendacao"], "revisor_concorda": rev.get("concorda") if rev else None,
            "decisao_humana": (o["humano"] or {}).get("decisao") or "pendente"}


def _filtros_de(p: dict) -> dict: return {k: v for k, v in p.items() if k in FILTROS and v not in (None, "")}


# --- ferramentas: cada uma devolve (resultado, fatos) ---
def f_indicadores(d: Dados, p: dict):
    k = d.kpis()
    fatos = {"ocorrencias_dia": k["ocorrencias_do_dia"], "linhas_afetadas": k["linhas_afetadas"], "decisoes": k["decisoes"]}
    if k["concordancia_ia_humano_pct"] is not None: fatos["concordancia_pct"] = k["concordancia_ia_humano_pct"]
    if k["precisao_2min_pct"] is not None: fatos["precisao_2min"] = k["precisao_2min_pct"]
    res = {"modo": d.modo, "horario_dos_dados_hora_do_rio": hora(d.horario), "ocorrencias_do_dia": k["ocorrencias_do_dia"], "linhas_afetadas": k["linhas_afetadas"],
           "por_tipo": k["por_tipo"], "por_hora": k["por_hora"], "decisoes_humanas": k["decisoes"],
           "concordancia_ia_humano_pct": k["concordancia_ia_humano_pct"], "meta_concordancia_pct": 85,
           "previsao_dentro_2min_pct": k["precisao_2min_pct"], "previsao_amostra": k["precisao_amostra"],
           "o_que_existe": "Só o sábado do replay (eventos, pareceres da IA e do revisor, decisões humanas) e a previsão de chegada. "
                           "Não há outros dias, clima, lotação, receita nem dado de passageiro."}
    return res, fatos


def f_consultar_eventos(d: Dados, p: dict):
    oc = list(reversed(_filtrar(d, p)))
    lim = min(int(p.get("limite") or 15), LIMITE_LINHAS)
    return {"total": len(oc), "mostrando": min(lim, len(oc)), "eventos": [_linha_evento(o) for o in oc[:lim]]}, {"total": len(oc)}


def f_consultar_decisoes(d: Dados, p: dict):
    oc = [o for o in _filtrar(d, _filtros_de(p)) if o["humano"]]
    if p.get("decisao_humana"): oc = [o for o in oc if o["humano"]["decisao"] == p["decisao_humana"]]
    por = collections.Counter(o["humano"]["decisao"] for o in oc)
    com_ia = [o for o in oc if o["ia"]["recomendacao"]]
    bate = sum((o["humano"]["decisao"] in ("aceitou", "ajustou")) == (o["ia"]["recomendacao"] == "avisar") for o in com_ia)
    conc = round(100 * bate / len(com_ia), 1) if com_ia else None
    lim = min(int(p.get("limite") or 15), LIMITE_LINHAS)
    linhas = [{"id_evento": o["id_evento"], "hora": o["hora"], "linha": o["linha"], "tipo": o["tipo"], "ia_recomendacao": o["ia"]["recomendacao"],
               "decisao_humana": o["humano"]["decisao"], "texto_final": (o["humano"].get("texto_final") or "")[:200]} for o in reversed(oc)][:lim]
    fatos = {"total": len(oc), **{f"decisao.{k}": v for k, v in por.items()}}
    if conc is not None: fatos["concordancia_pct"] = conc
    return {"total": len(oc), "por_decisao": dict(por), "concordancia_ia_humano_pct": conc,
            "nota": "concordância = a IA sugeriu avisar e o humano aceitou/ajustou, ou a IA sugeriu não avisar e o humano rejeitou",
            "decisoes": linhas}, fatos


def f_agregar(d: Dados, p: dict):
    oc = _filtrar(d, _filtros_de(p))
    cont = collections.Counter(_campo(o, p["por"]) for o in oc)
    top = min(int(p.get("top") or 10), 20)
    grupos = sorted(cont.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
    return ({"por": p["por"], "total": len(oc), "grupos_distintos": len(cont), "grupos": [{"chave": k, "quantidade": v} for k, v in grupos]},
            {"total": len(oc), "grupos_distintos": len(cont), **{f"grupo.{k}": v for k, v in grupos}})


def f_comparar_periodos(d: Dados, p: dict):
    f = _filtros_de(p)
    a = len(_filtrar(d, {**f, "desde_min_atras": p["a_desde_min_atras"], "ate_min_atras": p["a_ate_min_atras"]}))
    b = len(_filtrar(d, {**f, "desde_min_atras": p["b_desde_min_atras"], "ate_min_atras": p["b_ate_min_atras"]}))
    var = round(100 * (b - a) / a, 1) if a else None
    fatos = {"a": a, "b": b, **({"variacao_pct": var} if var is not None else {})}
    return {"a": a, "b": b, "variacao_pct_de_a_para_b": var}, fatos


def f_consultar_previsoes(d: Dados, p: dict):
    prec = d.precisao()
    por = prec["por_linha"]
    if p.get("linha"): por = {k: v for k, v in por.items() if k == p["linha"]}
    piores = sorted(por.items(), key=lambda kv: -kv[1]["erro_medio_s"])[:15]
    fatos = {"amostra": prec["amostra"]}
    if prec["pct_dentro_2min"] is not None: fatos["precisao_2min"] = prec["pct_dentro_2min"]
    for l, v in piores: fatos[f"linha.{l}.erro_medio_min"] = round(v["erro_medio_s"] / 60, 1)
    return {"pct_dentro_2min": prec["pct_dentro_2min"], "amostra": prec["amostra"], "erro_mediano_s": prec["erro_mediano_s"], "meta_pct": 90,
            "por_linha_piores": [{"linha": l, "amostra": v["amostra"], "erro_medio_min": round(v["erro_medio_s"] / 60, 1), "pct_dentro_2min": v["pct_dentro_2min"]}
                                 for l, v in piores]}, fatos


FUNCOES = {"indicadores": f_indicadores, "consultar_eventos": f_consultar_eventos, "consultar_decisoes": f_consultar_decisoes,
           "agregar": f_agregar, "comparar_periodos": f_comparar_periodos, "consultar_previsoes": f_consultar_previsoes}


# --- verificação: recontagem independente no registro cru (não usa Dados.ocorrencias nem as ferramentas) ---
def _crus(d: Dados, f: dict) -> list[dict]:
    eventos, _ = selecionar(d.reg)
    ordem = {"baixa": 0, "media": 1, "alta": 2}
    saida = []
    for e in eventos:
        t = ts(e["detectado_em"])
        if t > d.T + 1: continue
        if f.get("linha") and e["servico"] != f["linha"]: continue
        if f.get("tipo") and e["tipo"] != f["tipo"]: continue
        if f.get("desde_min_atras") is not None and t < d.T - f["desde_min_atras"] * 60: continue
        if f.get("ate_min_atras") is not None and t > d.T - f["ate_min_atras"] * 60: continue
        if f.get("gravidade_min") and ordem[gravidade(e)] < ordem[f["gravidade_min"]]: continue
        rec = ((d.reg.triagens.get(e["id_evento"]) or {}).get("parecer") or {}).get("recomendacao") or "sem_parecer"
        dec = (d.reg.decisoes.get(e["id_evento"]) or {}).get("decisao_humana") or "pendente"
        if f.get("recomendacao_ia") and rec != f["recomendacao_ia"]: continue
        if f.get("decisao_humana") and dec != f["decisao_humana"]: continue
        saida.append({**e, "_rec": rec, "_dec": dec})
    return saida


def recalcular(d: Dados, ferramenta: str, p: dict, fato: str):
    """Recalcula um fato contando no registro cru. None = este fato não tem caminho independente (refaz a consulta)."""
    f = _filtros_de(p)
    if f.get("zona") or p.get("por") == "zona": return None   # zona vem da posição: refaz a consulta
    if ferramenta == "consultar_eventos" and fato == "total": return len(_crus(d, f))
    if ferramenta == "consultar_decisoes":
        dec = [e for e in _crus(d, f) if e["_dec"] != "pendente"]
        if fato == "total": return len(dec)
        if fato.startswith("decisao."): return sum(e["_dec"] == fato[8:] for e in dec)
    if ferramenta == "agregar" and p.get("por") in ("linha", "tipo", "decisao_humana", "recomendacao_ia"):
        crus = _crus(d, f)
        chave = {"linha": "servico", "tipo": "tipo", "decisao_humana": "_dec", "recomendacao_ia": "_rec"}[p["por"]]
        if fato == "total": return len(crus)
        if fato == "grupos_distintos": return len({e[chave] for e in crus})
        if fato.startswith("grupo."): return sum(e[chave] == fato[6:] for e in crus)
    if ferramenta == "comparar_periodos" and fato in ("a", "b"):
        return len(_crus(d, {**f, "desde_min_atras": p[f"{fato}_desde_min_atras"], "ate_min_atras": p[f"{fato}_ate_min_atras"]}))
    if ferramenta == "indicadores":
        crus = _crus(d, {})
        if fato == "ocorrencias_dia": return len(crus)
        if fato == "linhas_afetadas": return len({e["servico"] for e in crus})
        if fato == "decisoes": return len(selecionar(d.reg)[1])
    return None


def _numeros(texto: str) -> list[float]:
    saida = []
    for m in re.finditer(r"(?<![\w.])\d+(?:[.,]\d+)?", texto):
        try: saida.append(float(m.group().replace(",", ".")))
        except ValueError: pass
    return saida


def _valores(obj, saida: set):
    if isinstance(obj, bool): return
    if isinstance(obj, (int, float)): saida.add(round(float(obj), 1)); return
    if isinstance(obj, str): saida.update(round(n, 1) for n in _numeros(obj)); return
    if isinstance(obj, dict):
        for k, v in obj.items(): _valores(k, saida); _valores(v, saida)
    if isinstance(obj, list):
        for v in obj: _valores(v, saida)


class Rodada:
    """Estado de uma pergunta: consultas feitas, fatos com nome e o que foi visto (para a verificação)."""
    def __init__(self, d: Dados, pergunta: str):
        self.d, self.pergunta = d, pergunta
        self.consultas: list[Consulta] = []
        self.chamadas: list[tuple[str, dict]] = []
        self.fatos: dict[str, tuple[int, str, float]] = {}   # "c2.total" -> (índice da chamada, nome do fato, valor)
        self.vistos: set[float] = set()
        _valores(pergunta, self.vistos)

    def executar(self, nome: str, p: dict) -> dict:
        if nome not in FUNCOES: return {"erro": f"ferramenta desconhecida: {nome}"}
        p = {k: v for k, v in (p or {}).items() if v is not None}
        res, fatos = FUNCOES[nome](self.d, p)
        i = len(self.chamadas) + 1
        self.chamadas.append((nome, p))
        nomes = {}
        for k, v in fatos.items():
            if v is None: continue
            self.fatos[f"c{i}.{k}"] = (i - 1, k, float(v))
            nomes[f"c{i}.{k}"] = v
        _valores(res, self.vistos)
        for k in ("desde_min_atras", "ate_min_atras", "a_desde_min_atras", "a_ate_min_atras", "b_desde_min_atras", "b_ate_min_atras"):
            if isinstance(p.get(k), int): self.vistos.update({float(p[k]), round(p[k] / 60, 1)})
        resumo = (f"{res['total']} encontradas" if "total" in res else f"a={res['a']}, b={res['b']}" if "a" in res
                  else f"{res.get('amostra', 0)} passagens comparadas" if nome == "consultar_previsoes" else f"{res.get('ocorrencias_do_dia', 0)} ocorrências no dia")
        self.consultas.append(Consulta(ferramenta=nome, parametros=p, resumo=resumo))
        return {"consulta": f"c{i}", **res, "fatos": nomes}

    def verificar(self, conclusao: str, blocos: list) -> tuple[bool, list[str]]:
        problemas = []
        for b in blocos:
            if isinstance(b, Numero):
                fato = self.fatos.get(b.chave)
                if fato is None or b.valor is None:
                    b.verificado = False; problemas.append(f"'{b.rotulo}' não cita um fato das consultas"); continue
                i, nome, valor = fato
                ferramenta, p = self.chamadas[i]
                novo = recalcular(self.d, ferramenta, p, nome)
                if novo is None: novo = FUNCOES[ferramenta](self.d, p)[1].get(nome)   # sem caminho independente: refaz a consulta
                b.verificado = novo is not None and abs(float(novo) - b.valor) < 0.05 and abs(valor - b.valor) < 0.05
                if not b.verificado: problemas.append(f"'{b.rotulo}' = {b.valor:g}, a recontagem deu {novo}")
        citados = []
        _valores(conclusao, s := set()); citados += list(s)
        for b in blocos:
            alvo = (b.texto if b.tipo == "texto" else b.linhas if b.tipo == "tabela" else [[p.valor for p in s.pontos] for s in b.series] if b.tipo == "grafico" else None)
            if alvo is not None: _valores(alvo, s := set()); citados += list(s)
        conhecidos = self.vistos | {round(v, 1) for _, _, v in self.fatos.values()}
        soltos = sorted({n for n in citados if n not in conhecidos and round(n) not in conhecidos and n not in (0.0, 1.0, 2.0)})
        if soltos: problemas.append("números que não vieram das consultas: " + ", ".join(f"{n:g}" for n in soltos[:5]))
        return not problemas, problemas


_ADAPTADOR = TypeAdapter(list[Bloco])


def montar_blocos(r: Rodada, brutos: list) -> list:
    """Valida os blocos do modelo pelo esquema fechado. O mapa é montado aqui, com coordenadas reais."""
    prontos = []
    for b in brutos[:8]:
        if not isinstance(b, dict): continue
        if b.get("tipo") == "mapa":
            f = _filtros_de(b.get("filtros") or {})
            oc = [o for o in _filtrar(r.d, f) if o["lat"] is not None][:200]
            prontos.append({"tipo": "mapa", "titulo": str(b.get("titulo") or "Onde aconteceu")[:120],
                            "alt": f"{len(oc)} ocorrências no mapa" + (f" (filtro: {json.dumps(f, ensure_ascii=False)})" if f else ""),
                            "marcadores": [Marcador(lat=o["lat"], lng=o["lng"], rotulo=f"{o['hora']} · linha {o['linha']} · {o['tipo_nome']} · {o['ponto']}"[:160]).model_dump() for o in oc]})
            continue
        if b.get("tipo") == "numero": b = {**b, "verificado": False}
        prontos.append(b)
    return _ADAPTADOR.validate_python(prontos)


def _cliente():
    """Único ponto que cria o cliente do modelo. Precisa ter a forma da API Anthropic (messages.create com tools).
    Com a camada de provedor (app/llm.py, LLM_PROVIDER=claude|gemini) usa ela; sem ela, o Claude direto."""
    try: from app import llm
    except ImportError: llm = None
    if llm is not None:
        if llm.motivo_indisponivel(): return None
        return llm.cliente(timeout=25.0)
    if not os.getenv("ANTHROPIC_API_KEY"): return None
    import anthropic
    return anthropic.Anthropic(timeout=25.0, max_retries=1)


def _modelo() -> str:
    if os.getenv("MODELO_PREFEITURA_AGENTE"): return os.environ["MODELO_PREFEITURA_AGENTE"]
    try:
        from app import llm
        return llm.modelo("prefeitura")
    except ImportError: return MODELO


def perguntar(pergunta: str, d: Dados, cliente=None) -> dict | None:
    """Roda o agente. Devolve {conclusao, blocos, consultas, sugestoes, verificado, uso} ou None (quem chama usa o plano B)."""
    cliente = cliente or _cliente()
    if cliente is None: return None
    r, modelo = Rodada(d, pergunta), _modelo()
    msgs = [{"role": "user", "content": f"Horário dos dados (replay, hora do Rio): {hora(d.horario)}.\nPergunta do gestor: {pergunta[:500]}"}]
    inicio, tokens = time.time(), 0
    for passo in range(MAX_PASSOS):
        ultimo = passo == MAX_PASSOS - 1 or tokens > MAX_TOKENS_PERGUNTA * 0.7 or time.time() - inicio > PRAZO_S * 0.7
        if ultimo and passo and not getattr(r, "_avisado", False):
            r._avisado = True
            aviso = {"type": "text", "text": "Limite de consultas atingido. Chame agora a ferramenta responder com o que você já tem."}
            if isinstance(msgs[-1]["content"], list): msgs[-1]["content"].append(aviso)
            else: msgs[-1]["content"] += "\n" + aviso["text"]
        try:
            resp = cliente.messages.create(model=modelo, max_tokens=4000, system=SISTEMA, tools=FERRAMENTAS, messages=msgs,
                                           output_config={"effort": "low"})
        except Exception as e:
            print("prefeitura: agente falhou na API:", repr(e)[:200]); return None
        tokens += (resp.usage.input_tokens or 0) + (resp.usage.output_tokens or 0)
        msgs.append({"role": "assistant", "content": resp.content})
        usos = [b for b in resp.content if b.type == "tool_use"]
        if not usos:
            if ultimo or resp.stop_reason not in ("end_turn", "max_tokens"): return None
            msgs.append({"role": "user", "content": "Termine chamando a ferramenta responder (com blocos), não com texto solto."})
            continue
        resultados, final = [], None
        for u in usos:
            if u.name == "responder":
                try:
                    entrada = u.input if isinstance(u.input, dict) else {}
                    brutos = entrada.get("blocos") or []
                    if isinstance(brutos, dict): brutos = [brutos]
                    if not isinstance(brutos, list): raise ValueError("blocos tem de ser uma lista")
                    sug = entrada.get("sugestoes") or []
                    if not isinstance(sug, list): sug = [sug]
                    blocos = montar_blocos(r, brutos)
                    final = {"conclusao": str(entrada.get("conclusao") or "")[:1200], "blocos": blocos,
                             "sugestoes": [str(s)[:200] for s in sug][:4]}
                    resultados.append({"type": "tool_result", "tool_use_id": u.id, "content": "ok"})
                except Exception as e:
                    resultados.append({"type": "tool_result", "tool_use_id": u.id, "is_error": True, "content": f"Blocos inválidos, corrija: {str(e)[:1500]}"})
                continue
            try: conteudo = json.dumps(r.executar(u.name, u.input if isinstance(u.input, dict) else {}), ensure_ascii=False, default=str)[:12000]
            except Exception as e: conteudo, erro = json.dumps({"erro": repr(e)[:200]}), True
            else: erro = False
            resultados.append({"type": "tool_result", "tool_use_id": u.id, "content": conteudo, **({"is_error": True} if erro else {})})
        if final is not None and final["conclusao"]:
            ok, problemas = r.verificar(final["conclusao"], final["blocos"])
            if problemas:
                final["blocos"].append(Texto(texto="Conferência automática: " + "; ".join(problemas) + ". Confira antes de usar."))
            if not any(isinstance(b, Fontes) for b in final["blocos"]):
                final["blocos"].append(Fontes(itens=[Fonte(nome="Registro do No Ponto", detalhe="Eventos do detector, pareceres da IA e do revisor, decisões humanas"),
                                                     Fonte(nome="GPS dos ônibus (SMTR, Prefeitura do Rio)", detalhe="Replay de um sábado gravado, com horário simulado")]))
            return {**final, "consultas": r.consultas, "verificado": ok, "uso": {"passos": passo + 1, "tokens": tokens, "segundos": round(time.time() - inicio, 1), "modelo": modelo}}
        msgs.append({"role": "user", "content": resultados})
        if time.time() - inicio > PRAZO_S or tokens > MAX_TOKENS_PERGUNTA: return None
    return None
