"""Bora: o agente do cidadão. A pessoa diz (por texto ou voz, transcrita no navegador) para onde vai, e o
Bora responde com as linhas diretas, quando o ônibus chega e os avisos que a operadora aprovou.

O modelo (Claude Haiku 5.5) escolhe as ferramentas, pergunta quando o lugar é ambíguo, e a resposta passa
pela mesma autoconferência da triagem: todo número e toda linha vêm de uma ferramenta.

LGPD: sem conta e sem guardar a conversa. A posição do aparelho (opcional) é usada só nesta resposta e
nunca vai para o modelo: ele só vê "minha_posicao". Preferências vêm do navegador a cada pedido.
"""
import json
import os
import time
import unicodedata

import anthropic

from app.previsao.modelo import iso
from app.previsao.baldeacao import planejar_com_troca
from app.previsao.rotas import indice, planejar
from app.triagem import ferramentas, guarda

MODELO_BORA = os.getenv("MODELO_BORA", "claude-haiku-5-5")
MAX_FERRAMENTAS = 5
LIMITE_RESPOSTA = 300
MAX_POR_HORA = int(os.getenv("BORA_MAX_POR_HORA", "300"))   # teto global de chamadas à IA (custo)
_chamadas: list[float] = []

SISTEMA = """Você é o Bora, assistente de ônibus da Prefeitura do Rio, para qualquer cidadão, inclusive cego.
A pessoa diz para onde quer ir. Use as ferramentas: buscar_lugar para achar origem e destino pelo nome,
rotas_diretas para as linhas sem baldeação, rotas_com_baldeacao quando não há linha direta (ou ela é
muito mais lenta), proximos_onibus e avisos_da_linha quando ajudar.
- Depois de achar origem e destino, peça rotas_diretas e rotas_com_baldeacao JUNTAS, na mesma resposta.
  Cada ferramenta de rota no máximo uma vez para o mesmo par de pontos: o resultado não muda.
- Se a origem não foi dita e a pessoa liberou a localização, use origem "minha_posicao".
- Se um lugar tem vários candidatos bem diferentes ou nenhum, PERGUNTE qual é (pergunta_de_volta=true).
- Respeite as preferências da pessoa (linhas a evitar, caminhada máxima, mais rápido ou menos caminhada).
- Você só sabe o que acontece agora. Para outro horário, diga que só consegue informar os ônibus de agora.
- Baldeação: no máximo uma troca. Diga onde trocar, quanto andar e quanto esperar. Se nem assim houver
  rota, diga com clareza e sugira um ponto maior perto.
- resposta é lida em voz alta: até 300 caracteres, comece pela linha e quando ela chega em minutos
  ("a 371 chega em cerca de 4 minutos"), sem siglas nem códigos de ponto, sem inventar número.
- opcoes: só linhas que vieram de rotas_diretas ou rotas_com_baldeacao (servico igual ao da ferramenta,
  ex.: "371" ou "371 + 383"), da melhor para a pior, no máximo 3.
- Só fale de ônibus no Rio. Para qualquer outro assunto, diga que só sabe de ônibus."""

SCHEMA = {
    "type": "object",
    "properties": {
        "resposta": {"type": "string"},
        "pergunta_de_volta": {"type": "boolean"},
        "opcoes": {"type": "array", "items": {
            "type": "object",
            "properties": {"servico": {"type": "string"}, "embarque": {"type": "string"}, "desembarque": {"type": "string"},
                           "minutos_ate_onibus": {"type": "number"}, "minutos_total": {"type": "number"}},
            "required": ["servico", "embarque", "desembarque", "minutos_ate_onibus", "minutos_total"],
            "additionalProperties": False}},
    },
    "required": ["resposta", "pergunta_de_volta", "opcoes"],
    "additionalProperties": False,
}

T_ = {"type": "string"}
FERRAMENTAS = [
    ferramentas._ferramenta("buscar_lugar", "Pontos de ônibus cujo nome parece com o lugar dito (rua, praça, bairro, terminal).", lugar=T_),
    ferramentas._ferramenta("rotas_diretas", "Linhas diretas (sem baldeação) da origem ao destino, com tempo porta a porta saindo agora. "
                            "origem e destino: stop_id de buscar_lugar, ou origem 'minha_posicao'.", origem=T_, destino=T_),
    ferramentas._ferramenta("rotas_com_baldeacao", "Rotas com uma troca de linha (duas linhas), com o ponto da troca, "
                            "a caminhada e a espera, saindo agora. Mesmos parâmetros de rotas_diretas.", origem=T_, destino=T_),
    ferramentas._ferramenta("proximos_onibus", "Próximos ônibus de todas as linhas num ponto, em minutos.", stop_id=T_),
    ferramentas._ferramenta("avisos_da_linha", "Avisos que a operadora aprovou para a linha agora.", servico=T_),
]
NOMES = {f["name"] for f in FERRAMENTAS}


def _sem_acento(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


class FontesBora:
    """Ferramentas do Bora sobre um previsor (ao vivo ou replay), no instante T."""

    def __init__(self, previsor, T, registro=None, posicao=None, modo="aovivo"):
        self.p, self.T, self.reg, self.posicao, self.modo = previsor, T, registro, posicao, modo
        self.rotas_encontradas: list[dict] = []   # rotas completas (com trecho), para a tela desenhar
        self._consultas: dict[tuple, dict] = {}     # (ferramenta, origem, destino) -> resposta já calculada

    def _coord(self, ref):
        if ref == "minha_posicao":
            if not self.posicao: raise LookupError("a pessoa não liberou a localização; pergunte de onde ela sai")
            return self.posicao
        coords = indice(self.p)["coords"]
        if ref not in coords: raise LookupError(f"ponto {ref} não existe; use buscar_lugar")
        return coords[ref]

    def buscar_lugar(self, lugar):
        alvo = _sem_acento(lugar).strip()
        if len(alvo) < 3: raise ValueError("nome curto demais")
        ix, nomes = indice(self.p), self.p.catalogo["nomes"]
        achados = [(sid, n) for sid, n in nomes.items() if alvo in _sem_acento(n) and sid in ix["coords"]]
        achados.sort(key=lambda x: len(x[1]))
        return {"lugar": lugar, "candidatos": [{"stop_id": sid, "nome": n} for sid, n in achados[:6]], "total": len(achados)}

    def _guardar(self, rotas):
        vistas = {r["servico"] for r in self.rotas_encontradas}
        self.rotas_encontradas += [r for r in rotas if r["servico"] not in vistas]

    def _repetida(self, chave):
        """Mesma consulta de rota de novo: devolve a mesma resposta, sem recalcular (o modelo às vezes repete)."""
        if chave in self._consultas: return self._consultas[chave] | {"observacao": "consulta repetida: mesmo resultado de antes"}

    def rotas_com_baldeacao(self, origem, destino):
        if (r := self._repetida(("troca", origem, destino))): return r
        rotas = planejar_com_troca(self.p, self._coord(origem), self._coord(destino), self.T, limite=3)
        self._guardar(rotas)
        return self._consultas.setdefault(("troca", origem, destino), {"agora": iso(self.T), "rotas": [
            {"servico": r["servico"], "embarque": r["embarque"]["nome"], "andar_ate_embarque_m": r["embarque"]["metros"],
             "troca_em": r["pernas"][0]["desembarque"]["nome"], "embarque_da_segunda": r["pernas"][1]["embarque"]["nome"],
             "andar_na_troca_m": r["troca"]["metros"], "esperar_na_troca_min": r["troca"]["espera_min"],
             "desembarque": r["desembarque"]["nome"], "minutos_ate_onibus": r["onibus"][0]["minutos_ate_embarque"],
             "minutos_total": r["minutos_total"]} for r in rotas]})

    def rotas_diretas(self, origem, destino):
        if (r := self._repetida(("direta", origem, destino))): return r
        rotas = planejar(self.p, self._coord(origem), self._coord(destino), self.T, limite=4)
        self._guardar(rotas)
        return self._consultas.setdefault(("direta", origem, destino), {"agora": iso(self.T), "rotas": [
            {"servico": r["servico"], "sentido": r["destino"], "embarque": r["embarque"]["nome"],
             "andar_ate_embarque_m": r["embarque"]["metros"], "desembarque": r["desembarque"]["nome"],
             "minutos_ate_onibus": r["onibus"][0]["minutos_ate_embarque"], "minutos_total": r["minutos_total"]} for r in rotas]})

    def proximos_onibus(self, stop_id):
        if stop_id not in self.p.catalogo["nomes"]: raise LookupError(f"ponto {stop_id} não existe")
        chegadas = self.p.proximos(stop_id, self.T)[:6]
        return {"ponto": self.p.catalogo["nomes"][stop_id],
                "chegadas": [{"linha": serv, "minutos": round((t - self.T) / 60, 1)} for t, v, serv in chegadas]}

    def avisos_da_linha(self, servico):
        if self.reg is None or self.modo != "replay": return {"linha": servico, "avisos": []}   # avisos vêm do replay
        aprovados = [d["texto_final"] for d in self.reg.decisoes.values()
                     if d["decisao_humana"] != "rejeitou" and d.get("texto_final")
                     and self.reg.eventos.get(d["id_evento"], {}).get("servico") == servico
                     and time.time() - d.get("publicado_em_real", 0) <= 1800]
        return {"linha": servico, "avisos": aprovados[-3:]}


def _historico(historico):
    """Histórico vindo do navegador: começa pela pessoa, alterna os papéis e termina no Bora."""
    out = []
    for h in historico:
        papel = "user" if h["papel"] == "cidadao" else "assistant"
        if not out and papel == "assistant": continue
        if out and out[-1]["role"] == papel: out[-1]["content"] += "\n" + h["texto"]
        else: out.append({"role": papel, "content": h["texto"]})
    if out and out[-1]["role"] == "user": out.pop()
    return out


def _pode_chamar():
    agora = time.time()
    _chamadas[:] = [t for t in _chamadas if agora - t < 3600]
    if len(_chamadas) >= MAX_POR_HORA: return False
    _chamadas.append(agora); return True


def conversar(mensagem: str, historico: list[dict], preferencias: dict, fontes: FontesBora, cliente=None) -> dict:
    """Uma rodada: devolve {resposta, pergunta_de_volta, opcoes, rotas, passos, modelo, situacao}."""
    passos, saidas = [], [{"mensagem_da_pessoa": mensagem}]
    base = {"opcoes": [], "rotas": [], "passos": passos, "modelo": MODELO_BORA, "pergunta_de_volta": False}
    if cliente is None and not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        return base | {"situacao": "indisponivel", "resposta": "O Bora está fora do ar agora. Use a busca de rotas da tela."}
    if not _pode_chamar():
        return base | {"situacao": "limite", "resposta": "Muita gente usando o Bora agora. Tente de novo em alguns minutos."}
    contexto = {"preferencias": preferencias, "localizacao_liberada": fontes.posicao is not None, "agora": iso(fontes.T)}
    mensagens = _historico(historico)
    mensagens.append({"role": "user", "content": json.dumps(contexto, ensure_ascii=False) + "\n" + mensagem})

    def chamar(msgs, sem):
        return cliente.messages.create(model=MODELO_BORA, max_tokens=2000, system=SISTEMA, tools=FERRAMENTAS, messages=msgs,
                                       tool_choice={"type": "none"} if sem else {"type": "auto"},
                                       output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}})
    for tentativa in range(2):
        try:
            cliente = cliente or anthropic.Anthropic(timeout=30.0, max_retries=1)
            resposta = ferramentas.investigar(chamar, mensagens, fontes, passos, saidas, MAX_FERRAMENTAS, NOMES)
        except anthropic.AnthropicError as e:
            print("bora indisponível:", repr(e)); resposta = None
        if resposta is None:
            return base | {"situacao": "indisponivel", "resposta": "Não consegui responder agora. Tente de novo."}
        try: dados = json.loads(next(b.text for b in resposta.content if b.type == "text"))
        except (StopIteration, json.JSONDecodeError):
            return base | {"situacao": "indisponivel", "resposta": "Não consegui responder agora. Tente de novo."}
        linhas_reais = {r["servico"] for r in fontes.rotas_encontradas}
        opcoes = [o for o in dados.get("opcoes", []) if o.get("servico") in linhas_reais][:3]   # linha inventada sai
        problemas = guarda.conferir(dados.get("resposta", ""), saidas, LIMITE_RESPOSTA)
        if not problemas:
            rotas = [r for r in fontes.rotas_encontradas if r["servico"] in {o["servico"] for o in opcoes}]
            return base | {"situacao": "ok", "resposta": dados["resposta"], "pergunta_de_volta": bool(dados.get("pergunta_de_volta")),
                           "opcoes": opcoes, "rotas": rotas, "modelo": resposta.model}
        mensagens.append({"role": "user", "content": "A conferência automática reprovou a resposta: " + "; ".join(problemas)
                          + ". Corrija usando só números das ferramentas."})
    return base | {"situacao": "texto_reprovado", "opcoes": opcoes,
                   "rotas": [r for r in fontes.rotas_encontradas if r["servico"] in {o["servico"] for o in opcoes}],
                   "resposta": "Achei estas opções, mas não consegui confirmar os tempos. Confira na tela."}
