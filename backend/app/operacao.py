"""Operação ao vivo: o detector roda no replay e cada evento novo vai para a triagem, em segundo plano.

Fluxo: replay (T) -> detector (regras) -> registro -> fila -> agente de triagem (LLM) -> registro
-> operadora decide pela tela (rota POST /triagem/{id}).
Custo: só eventos com confiança do detector >= CONFIANCA_MIN_TRIAGEM vão para a IA, e há teto por hora.
"""
import os
import queue
import threading
import time

from app.caos import Caos
from app.eventos.passagens import Passagens
from app.eventos.regras import Detector, carrega_frequencias, iso
from app.triagem.agente import triar
from app.triagem import revisor
from app.triagem.fontes import FontesReplay

TICK_S = 30
CONFIANCA_MIN_TRIAGEM = 0.6
MAX_TRIAGENS_POR_HORA = int(os.getenv("MAX_TRIAGENS_POR_HORA", "60"))
FREQUENCIAS = carrega_frequencias()   # programação do GTFS para a regra de viagem que não saiu


class Operacao:
    def __init__(self, previsor, replay, registro):
        self.prev, self.replay, self.reg = previsor, replay, registro
        self.trava = threading.RLock()          # detector e previsor não são seguros entre threads
        self.fila: queue.Queue[str] = queue.Queue()
        self.fila_caos: queue.Queue[str] = queue.Queue()   # eventos do modo caos furam a fila (demo ao vivo)
        self._triagens_recentes: list[float] = []
        self.volta = 0
        # Marca de quando a API subiu: com ela, um reinício não reaproveita ids já gravados no registro.
        self.execucao = format(int(time.time()) % 36 ** 4, "x")
        self.caos = Caos(self)
        self._novo_detector()

    def _novo_detector(self):
        """Uma volta do replay = um detector novo. O prefixo da volta mantém os ids únicos no registro."""
        self.caos.desfazer()   # o caos vale só até o replay recomeçar
        p = Passagens(self.prev.shapes, self.prev.pontos, self.prev.gps, self.prev.servico)
        self.det = Detector(p, self.prev.catalogo["nomes"], previsor=self.prev, frequencias=FREQUENCIAS)
        self.volta += 1
        self._ultimo_T = None

    def tick(self):
        T = self.replay.agora()
        with self.trava:
            if self._ultimo_T is not None and T < self._ultimo_T: self._novo_detector()   # o replay recomeçou
            primeiro = self._ultimo_T is None
            self._ultimo_T = T
            eventos = self.det.avancar(T)
        for ev in eventos:
            dados = ev.model_dump() | {"id_evento": f"{self.execucao}-v{self.volta}-{ev.id_evento}"}
            caos = self.caos.provocado(ev)
            if caos: dados |= {"caos": True, "descricao": dados["descricao"] + " (provocado pelo modo caos)"}
            anterior = self.reg.eventos.get(dados["id_evento"])
            novo = anterior is None
            # evento que só agora passou do corte (ex.: a segunda viagem que não saiu) também vai para a triagem
            subiu = not novo and float(anterior.get("confianca") or 0) < CONFIANCA_MIN_TRIAGEM <= ev.confianca
            self.reg.salvar_evento(dados)
            if novo and caos: self.fila_caos.put(dados["id_evento"])
            # O primeiro tick de cada volta processa de uma vez o dado anterior ao início do replay: esse acúmulo
            # fica no eventos.csv, mas não vai para a IA (gastaria o teto da hora com eventos velhos).
            elif (novo or subiu) and not primeiro and ev.confianca >= CONFIANCA_MIN_TRIAGEM: self.fila.put(dados["id_evento"])

    def _pode_triar(self):
        agora = time.time()
        self._triagens_recentes = [t for t in self._triagens_recentes if agora - t < 3600]
        return len(self._triagens_recentes) < MAX_TRIAGENS_POR_HORA

    def _proximo_da_fila(self):
        try: return self.fila_caos.get_nowait(), True
        except queue.Empty: pass
        try: return self.fila.get(timeout=1), False
        except queue.Empty: return None, False

    def triar_proximo(self):
        id_evento, caos = self._proximo_da_fila()
        if id_evento is None or id_evento in self.reg.triagens: return
        if not caos and not self._pode_triar():   # o caos (até 3 casos por volta) não conta no teto
            self.reg.salvar_triagem({"id_evento": id_evento, "avaliado_em": iso(self.replay.agora()),
                                     "situacao": "indisponivel", "motivo": f"limite de {MAX_TRIAGENS_POR_HORA} triagens por hora atingido",
                                     "parecer": None, "passos": []})
            return
        self._triagens_recentes.append(time.time())
        from app.triagem.modelos import Evento
        T = self.replay.agora()
        fontes = FontesReplay(self.prev, self.det, self.reg, T, self.trava)
        evento = Evento(**self.reg.eventos[id_evento])
        resultado = triar(evento, fontes, avaliado_em=iso(T))
        if resultado.parecer is not None:   # outro modelo tenta derrubar a recomendação
            resultado.revisao = revisor.revisar(evento, resultado.parecer, fontes)
            revisor.aplicar(resultado.parecer, resultado.revisao)
        self.reg.salvar_triagem(resultado.model_dump())

    def iniciar(self):
        def detector():
            while True:
                try: self.tick()
                except Exception as e: print("falha no detector:", repr(e))
                time.sleep(TICK_S)

        def triagem():
            while True:
                try: self.triar_proximo()
                except Exception as e: print("falha na triagem:", repr(e))

        threading.Thread(target=detector, daemon=True).start()
        threading.Thread(target=triagem, daemon=True).start()
