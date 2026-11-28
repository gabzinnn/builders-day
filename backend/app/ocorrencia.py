"""Ocorrência lançada pelo operador sem tirar ônibus: "atraso por motivo X" (D-015).

1. Mede a linha agora: trânsito dos trechos da linha (tempo recente ÷ típico, de todos os ônibus, só dado até T)
   e o tempo típico da viagem inteira.
2. A IA (provedor de app/llm.py) interpreta o motivo e devolve, por ferramenta com esquema fechado, a categoria,
   os minutos a mais e a recomendação ao passageiro. Ela vê a medição e não pode estimar menos que o medido.
   Sem IA (sem chave, sem crédito, erro), regras por palavra-chave fazem o mesmo.
3. O texto ao passageiro é montado aqui (não pela IA), com o motivo do operador entre aspas.
"""
import numpy as np

from app.motivo import categoria as categoria_por_regra

CATEGORIAS = ["problema mecânico no ônibus", "acidente", "trânsito intenso", "manifestação ou bloqueio da via", "chuva ou alagamento",
              "falta de motorista ou troca de turno", "problema de segurança", "passageiro passando mal", "ocorrência na operação"]
RECOMENDACOES = {"seguir": "pode seguir com esta linha", "considerar_outra": "vale considerar outra rota", "evitar_rota": "evite esta rota se puder"}
# Regras (sem IA): minutos a mais e recomendação por categoria.
REGRAS = {"problema mecânico no ônibus": (15, "evitar_rota"), "acidente": (20, "evitar_rota"), "trânsito intenso": (8, "seguir"),
          "manifestação ou bloqueio da via": (25, "evitar_rota"), "chuva ou alagamento": (15, "considerar_outra"),
          "falta de motorista ou troca de turno": (12, "considerar_outra"), "problema de segurança": (20, "evitar_rota"),
          "passageiro passando mal": (8, "seguir"), "ocorrência na operação": (10, "seguir")}
MAX_MIN = 120


def medir_linha(prev, servico: str, T: float) -> dict:
    """Trânsito de agora nos trechos da linha (mediana) e o tempo típico da viagem, em minutos. Vazio se faltar dado."""
    shapes = [s for s in prev.catalogo["linhas"].get(servico, {}) if s in getattr(prev, "perfis", {})]
    if not shapes: return {}
    fat = prev.condicoes(T - T % 300) if hasattr(prev, "condicoes") else {}
    vals = [fat[(a[0], b[0])] for s in shapes for a, b in zip(prev.pontos[s], prev.pontos[s][1:]) if (a[0], b[0]) in fat]
    viagem_min = float(max(prev.perfis[s][1][-1] for s in shapes)) / 60
    out = {"viagem_tipica_min": round(viagem_min)}
    if vals:
        f = float(np.median(vals))
        out |= {"transito_vezes_o_normal": round(f, 2), "trechos_medidos": len(vals),
                "minutos_a_mais_medidos": max(0, round((f - 1) * viagem_min))}
    return out


def _pela_ia(motivo: str, servico: str, medicao: dict) -> dict | None:
    from app import llm
    if llm.motivo_indisponivel(): return None
    try:
        r = llm.cliente(timeout=20.0).messages.create(
            model=llm.modelo("revisor"), max_tokens=400,
            system=("Você interpreta o motivo que o operador de ônibus do Rio lançou para um atraso e estima o impacto para o passageiro. "
                    "Use a medição do trânsito da linha (dados de GPS de agora) como piso quando o motivo for trânsito. "
                    "Ônibus enguiçado, acidente, bloqueio ou segurança: recomende evitar a rota. Seja conservador e não invente fatos."),
            tools=[{"name": "interpretar", "description": "Interpretação do motivo.",
                    "input_schema": {"type": "object", "required": ["categoria", "minutos_a_mais", "recomendacao", "justificativa"], "properties": {
                        "categoria": {"type": "string", "enum": CATEGORIAS},
                        "minutos_a_mais": {"type": "integer", "minimum": 0, "maximum": MAX_MIN},
                        "recomendacao": {"type": "string", "enum": list(RECOMENDACOES)},
                        "justificativa": {"type": "string", "description": "Uma frase curta para o operador, em português."}}}}],
            tool_choice={"type": "tool", "name": "interpretar"},
            messages=[{"role": "user", "content": f"Linha {servico}. Motivo do operador: \"{motivo[:200]}\". Medição de agora: {medicao or 'sem dado'}."}])
        x = next(b.input for b in r.content if b.type == "tool_use")
        if x.get("categoria") not in CATEGORIAS or x.get("recomendacao") not in RECOMENDACOES: return None
        return {"categoria": x["categoria"], "minutos": int(x["minutos_a_mais"]), "recomendacao": x["recomendacao"],
                "justificativa": str(x.get("justificativa", ""))[:300], "interpretado_por": llm.modelo("revisor")}
    except Exception as e:
        print("ocorrencia: IA falhou, usando regras:", repr(e)[:200])
        return None


def interpretar(motivo: str, servico: str, medicao: dict, usar_ia: bool = True) -> dict:
    x = (_pela_ia(motivo, servico, medicao) if usar_ia else None)
    if x is None:
        cat = categoria_por_regra(motivo)
        minutos, rec = REGRAS[cat]
        x = {"categoria": cat, "minutos": minutos, "recomendacao": rec, "interpretado_por": "regras-motivo-v1",
             "justificativa": "Estimativa por regra da categoria (IA indisponível)."}
    medido = medicao.get("minutos_a_mais_medidos")
    if x["categoria"] == "trânsito intenso" and medido is not None:   # compara com o que o GPS mede agora: nunca abaixo do medido
        x["minutos"] = max(x["minutos"], medido)
        x["justificativa"] += f" Trânsito medido na linha: {str(medicao['transito_vezes_o_normal']).replace('.', ',')} vezes o normal."
    x["minutos"] = max(1, min(MAX_MIN, x["minutos"]))
    return x


VALIDADE_AOVIVO_S = 3600   # no ao vivo, a ocorrência vale 1 h (relógio real); no replay, até a volta recomeçar
MAX_AOVIVO = 20


def novo_caso(prev, T, servico: str, quem: str, motivo: str, usar_ia: bool = True) -> dict:
    """Mede a linha em T, interpreta o motivo e monta o caso que vai ao passageiro (aviso, status e minutos da rota)."""
    from app.eventos.regras import iso
    medicao = medir_linha(prev, servico, T)
    x = interpretar(motivo, servico, medicao, usar_ia)
    return {"tipo": "ocorrencia", "servico": servico, "motivo": motivo.strip(), "categoria": x["categoria"], "impacto_min": x["minutos"],
            "recomendacao": x["recomendacao"], "justificativa": x["justificativa"], "interpretado_por": x["interpretado_por"],
            "medicao": medicao, "inicio": iso(T), "pedido_por": quem, "stop_id": "", "ponto": "", "shape_id": "",
            "veiculos_removidos": [], "buraco_previsto_vezes_o_normal": 0, "intervalo_normal_min": 0, "buraco_aparece_em_min": 0,
            "aviso": texto_ao_passageiro(servico, motivo, x)}


def ativas(state, modo: str) -> list[dict]:
    """Ocorrências e casos de caos que valem agora no modo: replay = volta atual; ao vivo = lançadas há menos de 1 h."""
    import time
    if modo == "aovivo":
        lista = getattr(state, "ocorrencias_aovivo", [])
        agora = time.time()
        lista[:] = [c for c in lista if c["expira_em"] > agora]
        return list(lista)
    op = getattr(state, "operacao", None)
    if op is None: return []
    return [c for c in [*op.caos.ocorrencias, *op.caos.ativos] if c.get("volta") == op.volta]


def atraso_da_linha(casos, servico: str) -> int:
    """Minutos a mais que o operador informou para a linha (só ocorrência; ônibus removido já some da previsão)."""
    return max((c["impacto_min"] for c in casos if c.get("tipo") == "ocorrencia" and c.get("servico") == servico), default=0)


def texto_ao_passageiro(servico: str, motivo: str, x: dict) -> str:
    return (f"Linha {servico}: {x['categoria']} (motivo informado pela operação: “{motivo.strip()}”). "
            f"Deve atrasar cerca de {x['minutos']} min; {RECOMENDACOES[x['recomendacao']]}.")
