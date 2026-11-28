"""API do Monitor Inteligente da Mobilidade.

Variáveis de ambiente:
  MODELO_PREVISAO  caminho do .pkl (padrão: backend/modelo/modelo-previsao.pkl, versionado)
  GPS_REPLAY       arquivos de GPS do replay, separados por vírgula
  REPLAY_INICIO    instante UTC do dado que o replay mostra quando a API sobe (padrão: 1º minuto + 15 min)
  FRONTEND_URL     origens liberadas no CORS, separadas por vírgula
  DATA_DIR         pasta dos dados (padrão: data/ na raiz do repo)
  SUPABASE_URL, SUPABASE_ANON_KEY   login do operador (sem elas, as rotas do operador respondem 503)
  ANTHROPIC_API_KEY                 triagem (sem ela, os alertas chegam como "triagem indisponível")
  MAX_TRIAGENS_POR_HORA             teto de chamadas à IA (padrão 60)
"""
import os, threading, time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.previsao.modelo import Previsor, ts, iso
from app.config import DATA_DIR as DATA, MODELO
from app.routes import operador, previsao
from app.registro import Registro
from app.operacao import Operacao



class Replay:
    """Relógio simulado: anda junto com o relógio real, a partir de um instante do dado."""
    def __init__(self, inicio, fim):
        self.inicio, self.fim, self.subiu = inicio, fim, time.time()

    def agora(self):
        duracao = self.fim - self.inicio
        return self.inicio + (time.time() - self.subiu) % duracao   # volta ao início quando o dado acaba


app = FastAPI(title="Monitor Inteligente da Mobilidade")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("FRONTEND_URL", "http://localhost:3000").split(","), allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
app.include_router(previsao.router)
app.include_router(operador.router)


@app.on_event("startup")
def carrega():
    p = Previsor(os.getenv("MODELO_PREVISAO", MODELO))
    gps = os.getenv("GPS_REPLAY", os.path.join(DATA, "oficial/mobilidade/caso-principal/gps-sabado-a.jsonl.xz")).split(",")
    p.carrega_gps(gps)
    tempos = [r[4] for regs in p.gps.values() for r in regs]
    ini = ts(os.environ["REPLAY_INICIO"]) if os.getenv("REPLAY_INICIO") else min(tempos) + 900
    app.state.previsor, app.state.replay = p, Replay(ini, max(tempos))
    threading.Thread(target=aquece_transito, daemon=True).start()
    app.state.registro = Registro()
    app.state.operacao = Operacao(p, app.state.replay, app.state.registro)   # detector + triagem em segundo plano
    app.state.operacao.iniciar()


def aquece_transito():
    """Calcula o trânsito de agora (~7 s para a rede inteira) antes de alguém pedir, a cada 5 min de dado."""
    while True:
        T = app.state.replay.agora()
        try: app.state.previsor.condicoes(T - T % 300)
        except Exception as e: print("falha ao calcular o trânsito:", repr(e))
        time.sleep(30)


@app.get("/")
def saude():
    """Estado da API e o horário simulado do replay (UTC)."""
    return {"ok": True, "horario_simulado": iso(app.state.replay.agora()), "modo": "replay"}
