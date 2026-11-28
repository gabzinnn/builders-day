"""Modo caos: o operador provoca um problema no replay para ver o sistema reagir ao vivo.

"Remover ônibus" tira do replay os ônibus que estão a caminho de um ponto da linha. O detector encontra o
buraco, a triagem e o revisor investigam e a operadora decide, como num evento real. Para o buraco aparecer
logo, o ponto escolhido é, entre os que a remoção deixa sem ônibus por tempo suficiente, aquele em que o
último ônibus passou há mais tempo (o buraco passa do limite do detector mais cedo).

Só mexe no replay (nunca nos dados oficiais nem no modo ao vivo). Tudo é desfeito quando o replay
recomeça. Eventos provocados ficam marcados (`caos`) e fora de eventos.csv e decisoes.csv.
"""
from app.eventos.regras import BURACO_FATOR, BURACO_MIN_S, iso
from app.motivo import aviso, categoria, impacto_min

MAX_ATIVOS = 3
MAX_OCORRENCIAS = 10
HORIZONTE_S = 900      # remove os ônibus previstos no ponto nos próximos 15 min


class Caos:
    def __init__(self, operacao):
        self.op = operacao
        self.ativos: list[dict] = []
        self._guardados: dict[str, list] = {}   # id_veiculo -> GPS original, para desfazer
        self.ocorrencias: list[dict] = []        # atrasos lançados sem tirar ônibus (app/ocorrencia.py)

    def remover_onibus(self, servico: str, quem: str, motivo: str = "") -> dict:
        op = self.op
        if len(self.ativos) >= MAX_ATIVOS: raise ValueError(f"Já há {MAX_ATIVOS} casos de caos ativos. Espere o replay recomeçar.")
        shapes = list(op.prev.catalogo["linhas"].get(servico, {}))
        if not shapes: raise LookupError("Linha não encontrada no replay.")
        with op.trava:
            T = op.replay.agora()
            escolha = self._melhor_ponto(shapes, T)
            if escolha is None: raise LookupError("Essa linha não tem ônibus a caminho com passagens suficientes no replay agora. Tente outra.")
            s, sid, razao, mediana, alvo, espera = escolha
            for v in alvo:
                self._guardados[v] = op.prev.gps[v]
                op.prev.gps[v] = [r for r in op.prev.gps[v] if r[0] < T]   # some daqui para a frente
        caso = {"servico": servico, "shape_id": s, "stop_id": sid, "ponto": op.prev.catalogo["nomes"].get(sid, sid),
                "veiculos_removidos": alvo, "inicio": iso(T), "inicio_epoch": T, "volta": op.volta, "pedido_por": quem,
                "buraco_previsto_vezes_o_normal": round(razao, 1), "intervalo_normal_min": round(mediana / 60, 1),
                "buraco_aparece_em_min": round(espera / 60 + 0.5, 1)}   # + meio minuto do tick do detector
        if motivo.strip():   # motivo do operador do ônibus: vira aviso ao passageiro (/avisos) e status no card da rota
            minutos = impacto_min(mediana, razao)
            caso |= {"motivo": motivo.strip(), "categoria": categoria(motivo), "impacto_min": minutos,
                     "aviso": aviso(servico, motivo, caso["ponto"], len(alvo), minutos)}
        self.ativos.append(caso)
        return {k: v for k, v in caso.items() if k != "inicio_epoch"}

    def lancar_ocorrencia(self, servico: str, quem: str, motivo: str, usar_ia: bool = True) -> dict:
        """Atraso por um motivo, sem tirar ônibus: a IA interpreta, compara com o trânsito medido e recomenda."""
        from app.ocorrencia import interpretar, medir_linha, texto_ao_passageiro
        op = self.op
        if servico not in op.prev.catalogo["linhas"]: raise LookupError("Linha não encontrada no replay.")
        if len(self.ocorrencias) >= MAX_OCORRENCIAS: raise ValueError(f"Já há {MAX_OCORRENCIAS} ocorrências ativas. Espere o replay recomeçar.")
        with op.trava: T = op.replay.agora(); medicao = medir_linha(op.prev, servico, T)
        x = interpretar(motivo, servico, medicao, usar_ia)
        caso = {"tipo": "ocorrencia", "servico": servico, "motivo": motivo.strip(), "categoria": x["categoria"], "impacto_min": x["minutos"],
                "recomendacao": x["recomendacao"], "justificativa": x["justificativa"], "interpretado_por": x["interpretado_por"],
                "medicao": medicao, "inicio": iso(T), "volta": op.volta, "pedido_por": quem, "stop_id": "", "ponto": "", "shape_id": "",
                "veiculos_removidos": [], "buraco_previsto_vezes_o_normal": 0, "intervalo_normal_min": 0, "buraco_aparece_em_min": 0,
                "aviso": texto_ao_passageiro(servico, motivo, x)}
        self.ocorrencias.append(caso)
        return caso

    def _melhor_ponto(self, shapes, T):
        """Buraco previsto num ponto = da última passagem até o primeiro ônibus que NÃO dá para tirar (ainda
        não saiu, ou é de outro traçado). Entre os pontos em que ele passa do limite do detector com folga,
        fica o que chega ao limite mais cedo; empate, o maior buraco."""
        op, det, melhor = self.op, self.op.det, None
        for s in shapes:
            for sid, _ in det.p.pontos.get(s, ()):
                lista = det.p.no_ponto.get((s, sid))
                mediana = det._mediana(s, sid, T) if lista else None
                if not mediana: continue
                alvo, proximo_fica = [], T + HORIZONTE_S
                for t, v, _ in op.prev.proximos(sid, T, horizonte=HORIZONTE_S):
                    if det.p.shape_atual(v) == s and v not in self._guardados: alvo.append(v)
                    else: proximo_fica = t; break
                if not alvo: continue
                limiar = max(BURACO_MIN_S, BURACO_FATOR * mediana)
                if proximo_fica - lista[-1][0] < limiar + 120: continue   # buraco previsto curto demais
                espera = max(0.0, limiar - (T - lista[-1][0]))
                razao = (proximo_fica - lista[-1][0]) / mediana
                candidato = (s, sid, float(razao), float(mediana), alvo, float(espera))
                if melhor is None or (espera, -razao) < (melhor[5], -melhor[2]): melhor = candidato
        return melhor

    def provocado(self, evento) -> bool:
        """Buraco na linha de um caso ativo, detectado depois do início dele, é efeito do caos."""
        return evento.tipo == "buraco" and any(
            c["servico"] == evento.servico and c["volta"] == self.op.volta and evento.detectado_em >= c["inicio"]
            for c in self.ativos)

    def desfazer(self):
        """Volta o GPS original (chamado quando o replay recomeça)."""
        for v, regs in self._guardados.items(): self.op.prev.gps[v] = regs
        self._guardados.clear()
        self.ativos.clear()
        self.ocorrencias.clear()
