"""API do Monitor Inteligente da Mobilidade.

Variáveis de ambiente:
  MODO             modo padrão da tela: aovivo (GPS atual da API da SMTR) ou replay (padrão: aovivo)
  MODELO_PREVISAO  caminho do .pkl (padrão: backend/modelo/modelo-previsao.pkl, versionado)
  GPS_REPLAY       arquivos de GPS do replay, separados por vírgula (sem arquivo, só o ao vivo sobe)
  FONTE_AOVIVO     gtfsrt (padrão: GTFS-Realtime vehicle-positions da SMTR, a cada 30 s, D-010) ou its (API JSON antiga)
  GTFS_RT_URL      feed vehicle-positions (padrão: https://dados.mobilidade.rio/gtfs/realtime/onibus/vehicle-positions)
  GTFS_ESTATICO_URL  GTFS estático atual, para route_id e trip_id (padrão: https://dados.mobilidade.rio/gtfs/schedule)
  SMTR_API_URL     API JSON antiga, só com FONTE_AOVIVO=its (padrão: https://its.mobilidade.rio/v1/geolocalizacao/veiculos)
  REPLAY_INICIO    instante UTC do dado que o replay mostra quando a API sobe (padrão: 1º minuto + 15 min)
  FRONTEND_URL     origens liberadas no CORS, separadas por vírgula
  DATA_DIR         pasta dos dados (padrão: data/ na raiz do repo)
  SUPABASE_URL, SUPABASE_ANON_KEY   login do operador (sem elas, as rotas do operador respondem 503)
  LLM_PROVIDER                      claude (padrão) ou gemini: provedor da IA (triagem, revisor, Bora, Pergunte aos dados)
  ANTHROPIC_API_KEY / GEMINI_API_KEY  chave do provedor escolhido (sem ela, os alertas chegam como "triagem indisponível")
  GEMINI_MODELO_*, LLM_MAX_CHAMADAS_HORA   modelos e teto de chamadas por hora (ver app/llm.py)
  EMAIL_PROVEDOR                    resend (padrão) ou brevo: quem envia o aviso por e-mail da agenda
  RESEND_API_KEY / BREVO_API_KEY, EMAIL_REMETENTE   chave do provedor e remetente (sem a chave, os avisos ficam desligados)
  MAX_TRIAGENS_POR_HORA             teto de chamadas à IA (padrão 60)
"""
import os, pickle, threading, time
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.previsao.aovivo import AoVivo
from app.previsao.modelo import Previsor, ts, iso
from app.config import DATA_DIR as DATA, MODELO
from app.routes import admin, bora, conta, operador, previsao
from app.agenda import Avisos
from app.conta import ContaIndisponivel, Contas
from fastapi.responses import JSONResponse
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
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("FRONTEND_URL", "http://localhost:3000").split(","), allow_methods=["GET", "POST", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])
app.include_router(previsao.router)
app.include_router(operador.router)
app.include_router(bora.router)
app.include_router(conta.router)
app.include_router(admin.router)


@app.exception_handler(ContaIndisponivel)
def conta_indisponivel(request, exc):   # banco de contas fora ou sem a tabela: 503 com o motivo, nunca um 500 mudo
    return JSONResponse(status_code=503, content={"detail": str(exc) or "As contas estão indisponíveis no momento. Tente de novo em instantes."})


@app.on_event("startup")
def carrega():
    """Sobe os dois modos com o mesmo modelo: cada um tem seu GPS e seu relógio (app.state.modos[nome] = (previsor, relógio))."""
    with open(os.getenv("MODELO_PREVISAO", MODELO), "rb") as f: modelo = pickle.load(f)
    modos = {}
    gps = os.getenv("GPS_REPLAY", os.path.join(DATA, "oficial/mobilidade/caso-principal/gps-sabado-a.jsonl.xz")).split(",")
    if all(os.path.exists(c) for c in gps):
        p = Previsor(modelo); p.carrega_gps(gps)
        tempos = [r[4] for regs in p.gps.values() for r in regs]
        ini = ts(os.environ["REPLAY_INICIO"]) if os.getenv("REPLAY_INICIO") else min(tempos) + 900
        modos["replay"] = (p, Replay(ini, max(tempos)))
    else: print("replay desligado: GPS não encontrado em", gps)
    vivo = AoVivo(Previsor(modelo))
    modos["aovivo"] = (vivo.p, vivo)
    threading.Thread(target=vivo.roda, daemon=True).start()
    app.state.modos = modos
    app.state.padrao = os.getenv("MODO", "aovivo") if os.getenv("MODO", "aovivo") in modos else "aovivo"
    threading.Thread(target=aquece_transito, daemon=True).start()
    app.state.registro = Registro()
    app.state.contas = Contas()   # conta opcional do passageiro (rotina e preferências)
    Avisos(app.state.contas, *modos["aovivo"], registro=app.state.registro).iniciar()   # e-mail "saia em 5 min" da agenda: só no ao vivo (horário real)
    if "replay" in modos:   # ponytail: detector e triagem seguem só no replay; ligar no ao vivo é outra tarefa
        app.state.previsor, app.state.replay = modos["replay"]
        app.state.operacao = Operacao(*modos["replay"], app.state.registro)   # detector + triagem em segundo plano
        app.state.operacao.iniciar()


def aquece_transito():
    """Calcula o trânsito de agora (~7 s para a rede inteira) antes de alguém pedir, a cada 5 min de dado."""
    while True:
        for nome, (p, relogio) in app.state.modos.items():
            T = relogio.agora()
            try: p.condicoes(T - T % 300)
            except Exception as e: print(f"falha ao calcular o trânsito ({nome}):", repr(e))
        time.sleep(30)


@app.get("/")
def saude():
    """Estado da API: modo padrão, modos disponíveis e o horário de cada um (UTC). No replay o horário é simulado."""
    modos = {}
    for nome, (_, relogio) in app.state.modos.items():
        modos[nome] = {"horario": iso(relogio.agora()), **(relogio.estado() if nome == "aovivo" else {"simulado": True})}
    from app import llm
    return {"ok": True, "modo": app.state.padrao, "modos": modos, "ia": llm.situacao()}
