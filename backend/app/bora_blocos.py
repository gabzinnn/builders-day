"""Blocos visuais da resposta do Bora (mapa da rota, diagrama da viagem, gráfico, próximos ônibus, linha).

O modelo só ESCOLHE quais blocos mostrar e em que ordem ({"tipo": "rota", "servico": "371"}). Os números de cada
bloco vêm daqui, dos dados que as ferramentas calcularam: um gráfico nunca tem valor inventado pela IA.
A tela desenha cada tipo com um componente próprio (nada de HTML vindo do modelo).
Trechos a pé são estimativas em linha reta a 1,2 m/s (não há motor de rotas de rua): a tela marca isso.
"""
import math

ANDAR_MS = 1.2


def _min(segundos): return round(max(0.0, segundos) / 60, 1)


def _metros(a, b):
    """Distância aproximada entre dois (lat, lng), boa para trechos a pé curtos."""
    dy = (a[0] - b[0]) * 110540
    dx = (a[1] - b[1]) * 111320 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy)


def _a_pe(de, para, rotulo, metros=None):
    if not de or not para: return None
    m = metros if metros is not None else _metros(de, para)   # metros pelas ruas, quando o planejador já calculou
    return {"rotulo": rotulo, "de": list(de), "para": list(para), "metros": round(m), "minutos": _min(m / ANDAR_MS), "estimativa": True}


def linha_do_tempo(rota: dict) -> list[dict]:
    """Etapas da viagem em minutos: andar, esperar, ônibus (e a troca, se houver), andar."""
    pernas = rota.get("pernas") or [rota]
    etapas, andar_ate = [], rota["embarque"]["metros"] / ANDAR_MS
    etapas.append({"modo": "a_pe", "rotulo": f"Andar até {rota['embarque']['nome']}", "minutos": _min(andar_ate)})
    primeiro = pernas[0]["onibus"][0]
    etapas.append({"modo": "espera", "rotulo": "Esperar o ônibus", "minutos": _min(primeiro["minutos_ate_embarque"] * 60 - andar_ate)})
    for i, perna in enumerate(pernas):
        bus = perna["onibus"][0]
        if i > 0:
            troca = rota.get("troca") or {}
            etapas.append({"modo": "a_pe", "rotulo": f"Trocar em {perna['embarque']['nome']}", "minutos": _min(troca.get("metros", 0) / ANDAR_MS)})
            etapas.append({"modo": "espera", "rotulo": "Esperar o segundo ônibus", "minutos": troca.get("espera_min", 0)})
        etapas.append({"modo": "onibus", "servico": perna["servico"], "rotulo": f"Linha {perna['servico']} até {perna['desembarque']['nome']}",
                       "minutos": bus["minutos_no_onibus"]})
    etapas.append({"modo": "a_pe", "rotulo": "Andar até o destino", "minutos": _min(rota["desembarque"]["metros"] / ANDAR_MS)})
    return etapas


def bloco_rota(rota: dict) -> dict:
    de, para = rota.get("_de"), rota.get("_para")
    emb, des = rota["embarque"], rota["desembarque"]
    return {"tipo": "rota", "servico": rota["servico"], "minutos_total": rota["minutos_total"],
            "rota": {k: v for k, v in rota.items() if not k.startswith("_")},
            "a_pe": [x for x in (_a_pe(de, (emb["lat"], emb["lng"]), "até o ponto", emb.get("metros")), _a_pe((des["lat"], des["lng"]), para, "até o destino", des.get("metros"))) if x],
            "linha_do_tempo": linha_do_tempo(rota)}


METRICAS = {"minutos_total": ("Tempo total da viagem", "min"), "minutos_ate_onibus": ("Tempo até o ônibus chegar", "min"),
            "caminhada_m": ("Quanto você anda", "m")}


def bloco_comparacao(rotas: list[dict], metrica: str) -> dict | None:
    if metrica not in METRICAS or len(rotas) < 2: return None
    titulo, unidade = METRICAS[metrica]
    valor = {"minutos_total": lambda r: r["minutos_total"], "caminhada_m": lambda r: r["caminhada_m"],
             "minutos_ate_onibus": lambda r: r["onibus"][0]["minutos_ate_embarque"]}[metrica]
    itens = sorted(({"rotulo": r["servico"], "valor": float(valor(r))} for r in rotas[:6]), key=lambda i: i["valor"])
    return {"tipo": "comparacao", "titulo": titulo, "unidade": unidade, "itens": itens}


def bloco_proximos(p, stop_id: str, T: float) -> dict | None:
    if stop_id not in p.catalogo["nomes"]: return None
    itens = [{"linha": serv, "minutos": round((t - T) / 60, 1)} for t, v, serv in p.proximos(stop_id, T)[:8]]
    return {"tipo": "proximos", "stop_id": stop_id, "ponto": p.catalogo["nomes"][stop_id], "itens": itens}


def montar(pedidos: list[dict], fontes) -> list[dict]:
    """Troca cada pedido do modelo pelo bloco com dados reais. Pedido inválido (linha que não veio de uma
    ferramenta, ponto desconhecido) é descartado em silêncio: nada inventado chega à tela."""
    rotas = {r["servico"]: r for r in fontes.rotas_encontradas}
    blocos, vistos = [], set()
    for pedido in pedidos[:6]:
        chave = tuple(pedido.get(k) for k in ("tipo", "servico", "stop_id", "metrica"))
        if chave in vistos: continue
        vistos.add(chave)
        try: bloco = _bloco(pedido, rotas, fontes)
        except (KeyError, TypeError, IndexError, ValueError) as e:   # um bloco ruim nunca derruba a resposta
            print("bora: bloco descartado:", pedido, repr(e)[:120]); bloco = None
        if bloco: blocos.append(bloco)
    return blocos


def _bloco(pedido, rotas, fontes) -> dict | None:
    tipo, servico = pedido.get("tipo"), pedido.get("servico")
    if tipo == "rota" and servico in rotas: return bloco_rota(rotas[servico])
    if tipo == "comparacao": return bloco_comparacao(list(rotas.values()), pedido.get("metrica") or "minutos_total")
    if tipo == "proximos": return bloco_proximos(fontes.p, pedido.get("stop_id", ""), fontes.T)
    if tipo == "linha" and servico in fontes.linhas_consultadas: return {"tipo": "linha", **fontes.linhas_consultadas[servico]}
    return None


def rota_segura(rota) -> dict | None:
    try: return bloco_rota(rota)
    except (KeyError, TypeError, IndexError, ValueError): return None
