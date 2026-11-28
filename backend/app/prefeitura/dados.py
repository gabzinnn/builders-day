"""Consultas somente leitura da Área da Prefeitura: ocorrências, KPIs, incidentes, recomendações, auditoria e saúde.

Tudo sai do registro (eventos do detector, triagens da IA e do revisor, decisões humanas) e do replay/ao vivo.
Nada de dado pessoal de passageiro. Ocorrências do modo caos ficam de fora (são demonstração).
Os eventos vêm do replay (sábado gravado, horário simulado): toda resposta leva `modo` e o horário dos dados.
"""
import collections
import datetime as dt
import time

from app.entregas import concordancia, selecionar
from app.eventos.regras import iso

RIO = dt.timezone(dt.timedelta(hours=-3))
CAUSA = {"buraco": "Falta de ônibus na linha (frota ou partida)", "viagem_nao_realizada": "Falta de ônibus na linha (frota ou partida)",
         "atraso": "Trânsito ou veículo lento", "comboio": "Intervalo mal regulado (ônibus juntos)", "desvio": "Mudança de itinerário"}
NOME_TIPO = {"buraco": "Buraco de intervalo", "atraso": "Atraso", "comboio": "Comboio", "desvio": "Desvio",
             "viagem_nao_realizada": "Viagem não saiu"}


def ts(s: str) -> float: return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
def hora(s: str) -> str: return dt.datetime.fromtimestamp(ts(s), RIO).strftime("%H:%M")


def gravidade(e: dict) -> str:
    c = float(e.get("confianca") or 0)
    if e["tipo"] in ("buraco", "viagem_nao_realizada") and c >= 0.6 or c >= 0.85: return "alta"
    return "media" if c >= 0.6 else "baixa"


class Dados:
    """Fotografia dos dados no momento da consulta. `estado` é o app.state do FastAPI (ou um falso nos testes)."""

    def __init__(self, estado):
        self.reg = estado.registro
        self.op = getattr(estado, "operacao", None)
        self.prev = getattr(estado, "previsor", None)
        replay = getattr(estado, "replay", None)
        self.modo = "replay"   # o detector e a triagem rodam só no replay (D-005)
        self.T = replay.agora() if replay else time.time()
        self.estado = estado
        self._coords = None

    @property
    def horario(self) -> str: return iso(self.T)

    # --- ocorrências ---
    def coords(self) -> dict:
        if self._coords is None:
            try:
                from app.previsao.rotas import indice
                self._coords = indice(self.prev)["coords"] if self.prev else {}
            except Exception: self._coords = {}
        return self._coords

    def nome_ponto(self, sid: str) -> str:
        return (self.prev.catalogo["nomes"].get(sid, sid) if self.prev else sid) if sid else ""

    def ocorrencias(self, linha: str | None = None, tipo: str | None = None, gravidade_min: str | None = None,
                    desde: float | None = None, ate: float | None = None) -> list[dict]:
        eventos, _ = selecionar(self.reg)
        ordem = {"baixa": 0, "media": 1, "alta": 2}
        saida = []
        for e in eventos:
            t = ts(e["detectado_em"])
            if t > self.T + 1: continue                       # o futuro do replay ainda não aconteceu
            if linha and e["servico"] != linha: continue
            if tipo and e["tipo"] != tipo: continue
            if desde is not None and t < desde: continue
            if ate is not None and t > ate: continue
            g = gravidade(e)
            if gravidade_min and ordem[g] < ordem[gravidade_min]: continue
            tri = self.reg.triagens.get(e["id_evento"]) or {}
            par, rev, dec = tri.get("parecer") or {}, tri.get("revisao") or {}, self.reg.decisoes.get(e["id_evento"]) or {}
            lat, lng = self.coords().get(e.get("stop_id") or "", (None, None))
            saida.append({
                "id_evento": e["id_evento"], "detectado_em": e["detectado_em"], "hora": hora(e["detectado_em"]),
                "tipo": e["tipo"], "tipo_nome": NOME_TIPO.get(e["tipo"], e["tipo"]), "linha": e["servico"],
                "id_veiculo": e.get("id_veiculo", ""), "stop_id": e.get("stop_id", ""), "ponto": self.nome_ponto(e.get("stop_id", "")),
                "lat": lat, "lng": lng, "descricao": e["descricao"], "evidencia": e["evidencia"],
                "confianca": float(e.get("confianca") or 0), "gravidade": g, "causa_provavel": CAUSA.get(e["tipo"], "Outra"),
                "ia": {"situacao": tri.get("situacao", "na_fila"), "modelo": tri.get("modelo_triagem", ""),
                       "recomendacao": par.get("recomendacao"), "confianca": par.get("confianca_triagem"),
                       "texto_sugerido": par.get("texto_sugerido", ""), "justificativa": par.get("justificativa", ""),
                       "acao_operacional": par.get("acao_operacional")},
                "revisor": {"situacao": rev.get("situacao"), "modelo": rev.get("modelo_revisor", ""), "concorda": rev.get("concorda"),
                            "argumento": rev.get("argumento", "")} if rev else None,
                "humano": {"decisao": dec.get("decisao_humana"), "operador": dec.get("operador", ""), "decidido_em": dec.get("decidido_em", ""),
                           "texto_final": dec.get("texto_final", "")} if dec else None,
            })
        return saida

    # --- precisão da previsão: previsão feita 10 min antes x passagem real no replay ---
    def precisao(self, janela_s=3600, amostra=120) -> dict:
        cache = getattr(self.estado, "_precisao_cache", None)
        if cache and abs(cache[0] - self.T) < 120: return cache[1]
        resultado = {"pct_dentro_2min": None, "amostra": 0, "erro_mediano_s": None, "por_linha": {}}
        det = getattr(self.op, "det", None) if self.op else None
        if det is None or self.prev is None: return resultado
        # A trava é a mesma do replay: se ele está ocupado (por exemplo, carregando depois de um deploy), não esperamos.
        # Devolvemos a última medida ou "carregando", em vez de deixar a tela pendurada.
        if not self.op.trava.acquire(timeout=2):
            return cache[1] if cache else {**resultado, "carregando": True}
        reais, erros, limite = [], [], time.time() + 4   # teto de 4 s de cálculo
        try:
            for (s, sid), lista in list(det.p.no_ponto.items()):
                for t, v in lista:
                    if self.T - janela_s <= t <= self.T: reais.append((t, v, sid))
            reais.sort(reverse=True)
            for t, v, sid in reais[: amostra * 3]:
                if time.time() > limite: break
                try: prevista = self.prev.preve(v, sid, t - 600)
                except Exception: prevista = None
                if prevista is None: continue
                erros.append((abs(prevista - t), self.prev.servico.get(v, "")))
                if len(erros) >= amostra: break
        finally:
            self.op.trava.release()
        if not erros: return resultado
        por_linha = collections.defaultdict(list)
        for e, serv in erros: por_linha[serv].append(e)
        valores = sorted(e for e, _ in erros)
        resultado = {"pct_dentro_2min": round(100 * sum(e <= 120 for e in valores) / len(valores), 1), "amostra": len(valores),
                     "erro_mediano_s": round(valores[len(valores) // 2]),
                     "por_linha": {s: {"amostra": len(es), "erro_medio_s": round(sum(es) / len(es)), "pct_dentro_2min": round(100 * sum(x <= 120 for x in es) / len(es), 1)}
                                   for s, es in por_linha.items() if s}}
        self.estado._precisao_cache = (self.T, resultado)
        return resultado

    # --- visão geral ---
    def por_hora(self, ocorrencias: list[dict]) -> list[dict]:
        cont = collections.Counter(o["hora"][:2] + "h" for o in ocorrencias)
        return [{"rotulo": h, "valor": cont[h]} for h in sorted(cont)]

    def kpis(self) -> dict:
        oc = self.ocorrencias()
        conc = concordancia(self.reg)
        prec = self.precisao()
        return {"modo": self.modo, "horario_dos_dados": self.horario,
                "precisao_2min_pct": prec["pct_dentro_2min"], "precisao_amostra": prec["amostra"],
                "ocorrencias_do_dia": len(oc), "linhas_afetadas": len({o["linha"] for o in oc}),
                "concordancia_ia_humano_pct": conc["concordancia_estrita_pct"], "decisoes": conc["decisoes"], "meta_concordancia_pct": 85,
                "por_hora": self.por_hora(oc), "por_tipo": dict(collections.Counter(o["tipo_nome"] for o in oc)),
                "mapa": [{"lat": o["lat"], "lng": o["lng"], "rotulo": f"{o['hora']} · {o['tipo_nome']} · linha {o['linha']} · {o['ponto']}"}
                         for o in oc if o["lat"] is not None][-200:]}

    # --- incidentes: ocorrências agrupadas por causa provável e região ---
    def incidentes(self) -> list[dict]:
        grupos = collections.defaultdict(list)
        for o in self.ocorrencias():
            regiao = (round(o["lat"] / 0.03), round(o["lng"] / 0.03)) if o["lat"] is not None else None
            grupos[(o["causa_provavel"], regiao)].append(o)
        saida = []
        for (causa, regiao), oc in grupos.items():
            pontos = collections.Counter(o["ponto"] for o in oc if o["ponto"])
            com_lat = [o for o in oc if o["lat"] is not None]
            saida.append({"causa_provavel": causa, "regiao": f"Perto de {pontos.most_common(1)[0][0]}" if pontos else "Sem local",
                          "ocorrencias": len(oc), "linhas": sorted({o["linha"] for o in oc}),
                          "inicio": min(o["hora"] for o in oc), "fim": max(o["hora"] for o in oc),
                          "gravidade": max((o["gravidade"] for o in oc), key=["baixa", "media", "alta"].index),
                          "lat": sum(o["lat"] for o in com_lat) / len(com_lat) if com_lat else None,
                          "lng": sum(o["lng"] for o in com_lat) / len(com_lat) if com_lat else None,
                          "ids": [o["id_evento"] for o in oc][:20]})
        return sorted(saida, key=lambda i: (-i["ocorrencias"], i["causa_provavel"]))

    # --- recomendações: regras simples e explicadas, com as ocorrências como fonte ---
    def ranking_reforco(self) -> list[dict]:
        cont = collections.defaultdict(collections.Counter)
        for o in self.ocorrencias(): cont[o["linha"]][o["tipo"]] += 1
        rank = []
        for linha, c in cont.items():
            pontos = 2 * (c["buraco"] + c["viagem_nao_realizada"]) + c["atraso"] + 0.5 * c["comboio"]
            if pontos: rank.append({"linha": linha, "pontuacao": pontos, "buracos": c["buraco"] + c["viagem_nao_realizada"],
                                    "atrasos": c["atraso"], "comboios": c["comboio"]})
        return sorted(rank, key=lambda r: (-r["pontuacao"], r["linha"]))

    def recomendacoes(self) -> list[dict]:
        oc = self.ocorrencias()
        por_linha = collections.defaultdict(list)
        for o in oc: por_linha[o["linha"]].append(o)
        recs = []
        for r in self.ranking_reforco()[:8]:
            if r["buracos"] + r["atrasos"] >= 2:
                recs.append({"acao": "reforco", "linha": r["linha"], "titulo": f"Reforçar a frota da linha {r['linha']}",
                             "justificativa": f"{r['buracos']} buraco(s) de intervalo e {r['atrasos']} atraso(s) detectados hoje.",
                             "fontes": [o["id_evento"] for o in por_linha[r["linha"]]][:10]})
        for linha, lista in por_linha.items():
            desvios = [o for o in lista if o["tipo"] == "desvio"]
            if desvios:
                recs.append({"acao": "desvio", "linha": linha, "titulo": f"Conferir o itinerário da linha {linha}",
                             "justificativa": f"{len(desvios)} ônibus saíram do traçado, perto de {desvios[0]['ponto'] or 'local sem nome'}.",
                             "fontes": [o["id_evento"] for o in desvios][:10]})
            avisar = [o for o in lista if o["ia"]["recomendacao"] == "avisar" and not o["humano"]]
            if avisar:
                recs.append({"acao": "aviso", "linha": linha, "titulo": f"Decidir o aviso ao passageiro da linha {linha}",
                             "justificativa": f"A IA sugere avisar em {len(avisar)} ocorrência(s) que ainda esperam decisão humana.",
                             "fontes": [o["id_evento"] for o in avisar][:10]})
        return recs

    # --- auditoria e saúde ---
    def auditoria(self, chat: list[dict]) -> list[dict]:
        trilha = []
        for o in self.ocorrencias():
            if o["humano"]:
                trilha.append({"quando": o["humano"]["decidido_em"], "tipo": "decisao", "id": o["id_evento"],
                               "resumo": f"Linha {o['linha']} · {o['tipo_nome']}: IA {o['ia']['recomendacao'] or 'sem parecer'}, "
                                         f"revisor {'concorda' if (o['revisor'] or {}).get('concorda') else 'discorda' if o['revisor'] and o['revisor'].get('concorda') is False else 'não revisou'}, "
                                         f"humano {o['humano']['decisao']}", "quem": o["humano"]["operador"]})
        for c in chat:
            trilha.append({"quando": c["criado_em"], "tipo": "chat", "id": c["id"], "resumo": f"Pergunta: {c['pergunta']} → {c['conclusao']}",
                           "quem": c.get("quem", ""), "verificado": c.get("verificado")})
        return sorted(trilha, key=lambda x: x["quando"], reverse=True)

    def saude(self) -> dict:
        vivo = self.estado.modos.get("aovivo", (None, None))[1] if hasattr(self.estado, "modos") else None
        estado_vivo = vivo.estado() if vivo else {}
        ultimo = estado_vivo.get("ultimo_minuto")
        return {"modo_padrao": getattr(self.estado, "padrao", self.modo), "modos": sorted(getattr(self.estado, "modos", {}) or []),
                "replay_horario": self.horario, "aovivo": {**estado_vivo,
                "atraso_do_gps_s": round(time.time() - ts(ultimo)) if ultimo else None,
                "falhas_24h": len(getattr(vivo, "falhas", []) or []), "qualidade_ultimo_minuto": getattr(vivo, "qualidade", {}) or {}}}
