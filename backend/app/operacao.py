"""Operação ao vivo: o detector roda no replay e cada evento novo vai para a triagem, em segundo plano.

Fluxo: replay (T) -> detector (regras) -> registro -> fila -> agente de triagem (LLM) -> registro
-> operadora decide pela tela (rota POST /triagem/{id}).
Custo: só eventos com confiança do detector >= CONFIANCA_MIN_TRIAGEM vão para a IA, e há teto por hora.
"""
import os
import queue
import threading
import time

from app.eventos.passagens import Passagens
from app.eventos.regras import Detector, iso
from app.triagem.agente import triar
from app.triagem import revisor
from app.triagem.fontes import FontesReplay

TICK_S = 30
CONFIANCA_MIN_TRIAGEM = 0.6
MAX_TRIAGENS_POR_HORA = int(os.getenv("MAX_TRIAGENS_POR_HORA", "60"))


class Operacao:
    def __init__(self, previsor, replay, registro):
        self.prev, self.replay, self.reg = previsor, replay, registro
        self.trava = threading.RLock()          # detector e previsor não são seguros entre threads
        self.fila: queue.Queue[str] = queue.Queue()
        self._triagens_recentes: list[float] = []
        self.volta = 0
        # Marca de quando a API subiu: com ela, um reinício não reaproveita ids já gravados no registro.
        self.execucao = format(int(time.time()) % 36 ** 4, "x")
        self._novo_detector()

    def _novo_detector(self):
        """Uma volta do replay = um detector novo. O prefixo da volta mantém os ids únicos no registro."""
        p = Passagens(self.prev.shapes, self.prev.pontos, self.prev.gps, self.prev.servico)
        self.det = Detector(p, self.prev.catalogo["nomes"], previsor=self.prev)
        self.volta += 1
        self._ultimo_T = None

    def tick(self):
        T = self.replay.agora()
        with self.trava:
            if self._ultimo_T is not None and T < self._ultimo_T: self._novo_detector()   # o replay recomeçou
            self._ultimo_T = T
            eventos = self.det.avancar(T)
        for ev in eventos:
            dados = ev.model_dump() | {"id_evento": f"{self.execucao}-v{self.volta}-{ev.id_evento}"}
            novo = dados["id_evento"] not in self.reg.eventos
            self.reg.salvar_evento(dados)
            if novo and ev.confianca >= CONFIANCA_MIN_TRIAGEM: self.fila.put(dados["id_evento"])

    def _pode_triar(self):
        agora = time.time()
        self._triagens_recentes = [t for t in self._triagens_recentes if agora - t < 3600]
        return len(self._triagens_recentes) < MAX_TRIAGENS_POR_HORA

    def triar_proximo(self):
        id_evento = self.fila.get()
        if id_evento in self.reg.triagens: return
        if not self._pode_triar():
            self.reg.salvar_triagem({"id_evento": id_evento, "avaliado_em": iso(self.replay.agora()),
                                     "situacao": "indisponivel", "motivo": "limite de triagens por hora", "parecer": None, "passos": []})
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
