"""Bora: o agente do cidadão. A pessoa diz (por texto ou voz, transcrita no navegador) para onde vai, e o
Bora responde com as linhas diretas, quando o ônibus chega e os avisos que a operadora aprovou.

O modelo (Claude Haiku 5.5) escolhe as ferramentas, pergunta quando o lugar é ambíguo, e a resposta passa
pela mesma autoconferência da triagem: todo número e toda linha vêm de uma ferramenta.

LGPD: sem conta e sem guardar a conversa. A posição do aparelho (opcional) é usada só nesta resposta e
nunca vai para o modelo: ele só vê "minha_posicao". Preferências vêm do navegador a cada pedido.
"""
import bisect
import collections
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

import anthropic

from app import llm

from app.previsao.modelo import iso
from app.previsao.baldeacao import planejar_com_troca
from app.previsao.a_pe import paradas_a_pe
from app.previsao.rotas import indice, paradas_perto, planejar
from app.triagem import ferramentas, guarda
from app import bora_blocos

MODELO_BORA = llm.modelo("bora")   # muda com LLM_PROVIDER (app/llm.py)
MAX_FERRAMENTAS = 7
LIMITE_RESPOSTA = 400
MAX_POR_HORA = int(os.getenv("BORA_MAX_POR_HORA", "300"))   # teto global de chamadas à IA (custo)
_chamadas: list[float] = []
# Resposta que só promete consultar, sem ter consultado nada: o modelo encerrou cedo e volta para usar as ferramentas.
PROMESSA = re.compile(r"vou (consultar|verificar|checar|buscar|olhar)|um momento|aguarde|só um instante", re.IGNORECASE)

SISTEMA = """Você é o Bora, assistente de ônibus da Prefeitura do Rio, para qualquer cidadão, inclusive cego.
Converse como um app de mapas: ajude a ir de um lugar a outro, diga quando o ônibus chega num ponto, explique
uma linha (para onde vai, quantos ônibus estão rodando agora, se há aviso), ache pontos perto da pessoa.

Ferramentas: buscar_lugar (nome de ponto, praça, terminal), buscar_endereco (rua e número, bairro, lugar
conhecido, quando buscar_lugar não achar), pontos_perto_de_mim (se a pessoa liberou a localização),
rotas_diretas e rotas_com_baldeacao (peça as DUAS juntas, na mesma resposta, uma vez por par de lugares),
proximos_onibus, info_da_linha e avisos_da_linha. Origem e destino de rota: stop_id ou id "end:..." de buscar_lugar
(o candidato pelo_mapa é o bairro ou lugar no mapa; prefira-o para bairro), o id "end:..." de buscar_endereco, ou "minha_posicao".
- Se a origem não foi dita e a pessoa liberou a localização, use "minha_posicao". Se não liberou, pergunte.
- Lugar com candidatos bem diferentes ou nenhum: PERGUNTE qual é (pergunta_de_volta=true).
- Respeite as preferências (linhas a evitar, caminhada máxima, mais rápido ou menos caminhada).
- Você só sabe o que acontece agora. Para outro horário, diga que só informa os ônibus de agora.
- Baldeação: no máximo uma troca. Diga onde trocar, quanto andar e quanto esperar.
- resposta é lida em voz alta: até 400 caracteres, frases curtas, minutos por extenso ("cerca de 4
  minutos"), sem siglas nem códigos de ponto, sem inventar número.
- opcoes: só linhas que vieram de rotas_diretas ou rotas_com_baldeacao (servico exatamente igual), da
  melhor para a pior, no máximo 3.
- blocos: o que a tela deve DESENHAR, na ordem, além do texto (no máximo 4). Tipos:
  "rota" (servico de uma rota encontrada: mapa com o trajeto, trechos a pé e o passo a passo da viagem;
  use para a melhor opção e, se ajudar, a segunda), "comparacao" (gráfico comparando as rotas encontradas;
  metrica "minutos_total", "minutos_ate_onibus" ou "caminhada_m"), "proximos" (stop_id: painel de próximos
  ônibus num ponto), "linha" (servico consultado em info_da_linha). Campos que não se aplicam vão vazios.
- NUNCA responda "vou consultar" ou "um momento": chame as ferramentas AGORA, nesta mesma resposta, e
  só responda depois, com os dados. A pessoa não vê a sua resposta antes de você terminar.
- Só fale de ônibus e transporte no Rio. Para outro assunto, diga com gentileza que só sabe disso."""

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
        "blocos": {"type": "array", "items": {
            "type": "object",
            "properties": {"tipo": {"type": "string", "enum": ["rota", "comparacao", "proximos", "linha"]},
                           "servico": {"type": "string"}, "stop_id": {"type": "string"},
                           "metrica": {"type": "string", "enum": ["minutos_total", "minutos_ate_onibus", "caminhada_m", ""]}},
            "required": ["tipo", "servico", "stop_id", "metrica"],
            "additionalProperties": False}},
    },
    "required": ["resposta", "pergunta_de_volta", "opcoes", "blocos"],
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
    ferramentas._ferramenta("buscar_endereco", "Endereço, bairro ou lugar conhecido no Rio (OpenStreetMap). Devolve ids 'end:...' "
                            "para usar como origem ou destino de rota.", endereco=T_),
    ferramentas._ferramenta("pontos_perto_de_mim", "Pontos de ônibus a até 600 m da pessoa e as linhas que passam neles "
                            "(só se ela liberou a localização).", raio_m={"type": "integer"}),
    ferramentas._ferramenta("info_da_linha", "Sobre uma linha: sentidos, número de pontos, ônibus rodando agora e avisos.", servico=T_),
]
NOMES = {f["name"] for f in FERRAMENTAS}


def _sem_acento(s): return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


class FontesBora:
    """Ferramentas do Bora sobre um previsor (ao vivo ou replay), no instante T."""

    def __init__(self, previsor, T, registro=None, posicao=None, modo="aovivo"):
        self.p, self.T, self.reg, self.posicao, self.modo = previsor, T, registro, posicao, modo
        self.rotas_encontradas: list[dict] = []   # rotas completas (com trecho), para a tela desenhar
        self.linhas_consultadas: dict[str, dict] = {}   # servico -> resumo de info_da_linha (bloco "linha")
        self._lugares: dict[str, tuple] = {}          # "end:N" -> (lat, lng, nome) de buscar_endereco
        self._consultas: dict[tuple, dict] = {}     # (ferramenta, origem, destino) -> resposta já calculada

    def _coord(self, ref):
        if ref.startswith("end:"):
            if ref not in self._lugares: raise LookupError(f"{ref} não existe; use buscar_endereco")
            return self._lugares[ref][:2]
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
        # Nome de ponto engana para bairro ("Botafogo" acha "Fazenda Botafogo", em Acari; "Centro" acha "Centro Metropolitano",
        # na Barra). Um candidato por lugar (~1 km): primeiro o nome igual ao dito, depois onde há mais pontos com esse nome.
        grupos = collections.defaultdict(list)
        for sid, n in achados:
            la, lo = ix["coords"][sid]; grupos[(round(la / 0.01), round(lo / 0.01))].append((sid, n))
        def nota(g): return (-max(_sem_acento(n).strip() == alvo for _, n in g), -len(g))
        cands = [{"stop_id": min(g, key=lambda x: len(x[1]))[0], "nome": min(g, key=lambda x: len(x[1]))[1], "pontos_com_esse_nome": len(g)}
                 for g in sorted(grupos.values(), key=nota)[:5]]
        try:   # o mapa (OpenStreetMap) acerta bairro e lugar conhecido: vem primeiro, se responder
            mapa = self.buscar_endereco(f"{lugar}, Rio de Janeiro")["candidatos"][:1]
            cands = [{"id": c["id"], "nome": c["nome"], "pelo_mapa": True} for c in mapa] + cands
        except (LookupError, ValueError, KeyError): pass
        return {"lugar": lugar, "candidatos": cands, "total": len(achados)}

    def _guardar(self, rotas, de=None, para=None):
        """Guarda as rotas para a tela; `_de`/`_para` (origem e destino reais) servem aos trechos a pé do mapa."""
        vistas = {r["servico"] for r in self.rotas_encontradas}
        self.rotas_encontradas += [r | {"_de": de, "_para": para} for r in rotas if r["servico"] not in vistas]

    def buscar_endereco(self, endereco):
        """OpenStreetMap (Nominatim), limitado ao município do Rio. Coordenadas ficam aqui; o modelo vê só nome e id."""
        if len(endereco.strip()) < 3: raise ValueError("endereço curto demais")
        q = urllib.parse.urlencode({"q": endereco, "format": "json", "limit": 4, "countrycodes": "br", "bounded": 1,
                                    "viewbox": "-43.80,-22.74,-43.09,-23.10", "accept-language": "pt-BR"})
        req = urllib.request.Request("https://nominatim.openstreetmap.org/search?" + q, headers={"User-Agent": "NoPonto-prototipo/0.1"})
        try:
            with urllib.request.urlopen(req, timeout=8) as r: achados = json.load(r)
        except OSError as e:
            raise LookupError(f"busca de endereço fora do ar agora ({type(e).__name__}); use buscar_lugar") from e
        out = []
        for a in achados:
            ref = f"end:{len(self._lugares) + 1}"
            self._lugares[ref] = (float(a["lat"]), float(a["lon"]), a["display_name"])
            out.append({"id": ref, "nome": ", ".join(a["display_name"].split(", ")[:3])})
        return {"endereco": endereco, "candidatos": out}

    def pontos_perto_de_mim(self, raio_m=600):
        if not self.posicao: raise LookupError("a pessoa não liberou a localização; pergunte onde ela está")
        perto = paradas_a_pe(self.p, *self.posicao, max(100, min(int(raio_m), 1000)))[:5]   # metros andando pelas ruas
        ids = {sid for sid, _ in perto}
        linhas = {sid: set() for sid in ids}
        ix = indice(self.p)
        for s, pts in self.p.pontos.items():
            if s not in ix["shape"]: continue
            for sid, _ in pts:
                if sid in ids: linhas[sid].add(ix["shape"][s][0])
        nomes = self.p.catalogo["nomes"]
        return {"pontos": [{"stop_id": sid, "nome": nomes.get(sid, sid), "metros": round(m), "linhas": sorted(linhas[sid])[:12]}
                           for sid, m in perto]}

    def info_da_linha(self, servico):
        sentidos = self.p.catalogo["linhas"].get(servico)
        if not sentidos: raise LookupError(f"linha {servico} não encontrada")
        rodando = 0
        for v, regs in self.p.gps.items():
            if self.p.servico.get(v) != servico: continue
            i = bisect.bisect_left(regs, (self.T,)) - 1
            if i >= 0 and self.T - regs[i][0] <= 300: rodando += 1
        resumo = {"servico": servico, "sentidos": [{"destino": d, "pontos": len(self.p.pontos.get(s, []))} for s, d in sentidos.items()],
                  "onibus_rodando_agora": rodando, "avisos": self.avisos_da_linha(servico)["avisos"]}
        self.linhas_consultadas[servico] = resumo
        return resumo

    def _repetida(self, chave):
        """Mesma consulta de rota de novo: devolve a mesma resposta, sem recalcular (o modelo às vezes repete)."""
        if chave in self._consultas: return self._consultas[chave] | {"observacao": "consulta repetida: mesmo resultado de antes"}

    def rotas_com_baldeacao(self, origem, destino):
        if (r := self._repetida(("troca", origem, destino))): return r
        de, para = self._coord(origem), self._coord(destino)
        rotas = planejar_com_troca(self.p, de, para, self.T, limite=3)
        self._guardar(rotas, de, para)
        return self._consultas.setdefault(("troca", origem, destino), {"agora": iso(self.T), "rotas": [
            {"servico": r["servico"], "embarque": r["embarque"]["nome"], "andar_ate_embarque_m": r["embarque"]["metros"],
             "troca_em": r["pernas"][0]["desembarque"]["nome"], "embarque_da_segunda": r["pernas"][1]["embarque"]["nome"],
             "andar_na_troca_m": r["troca"]["metros"], "esperar_na_troca_min": r["troca"]["espera_min"],
             "desembarque": r["desembarque"]["nome"], "minutos_ate_onibus": r["onibus"][0]["minutos_ate_embarque"],
             "minutos_total": r["minutos_total"], "estimado": any(x["onibus"][0].get("estimado") for x in r["pernas"])} for r in rotas]})

    def rotas_diretas(self, origem, destino):
        if (r := self._repetida(("direta", origem, destino))): return r
        de, para = self._coord(origem), self._coord(destino)
        rotas = planejar(self.p, de, para, self.T, limite=4)
        self._guardar(rotas, de, para)
        return self._consultas.setdefault(("direta", origem, destino), {"agora": iso(self.T), "rotas": [
            {"servico": r["servico"], "sentido": r["destino"], "embarque": r["embarque"]["nome"],
             "andar_ate_embarque_m": r["embarque"]["metros"], "desembarque": r["desembarque"]["nome"],
             "minutos_ate_onibus": r["onibus"][0]["minutos_ate_embarque"], "minutos_total": r["minutos_total"],
             "estimado": bool(r["onibus"][0].get("estimado"))} for r in rotas]})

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


def _limpas(rotas):
    """Rotas para a tela, sem os campos internos (_de, _para)."""
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rotas]


def _pode_chamar():
    agora = time.time()
    _chamadas[:] = [t for t in _chamadas if agora - t < 3600]
    if len(_chamadas) >= MAX_POR_HORA: return False
    _chamadas.append(agora); return True


def conversar(mensagem: str, historico: list[dict], preferencias: dict, fontes: FontesBora, cliente=None) -> dict:
    """Uma rodada: devolve {resposta, pergunta_de_volta, opcoes, rotas, passos, modelo, situacao}."""
    passos, saidas = [], [{"mensagem_da_pessoa": mensagem}]
    base = {"opcoes": [], "rotas": [], "blocos": [], "passos": passos, "modelo": MODELO_BORA, "pergunta_de_volta": False}
    if cliente is None and llm.motivo_indisponivel():
        print("bora indisponível:", llm.motivo_indisponivel())
        return base | {"situacao": "indisponivel", "motivo": llm.motivo_indisponivel(),
                       "resposta": "O Bora está fora do ar agora. Use a busca de rotas da tela."}
    if not _pode_chamar():
        return base | {"situacao": "limite", "resposta": "Muita gente usando o Bora agora. Tente de novo em alguns minutos."}
    contexto = {"preferencias": preferencias, "localizacao_liberada": fontes.posicao is not None, "agora": iso(fontes.T)}
    mensagens = _historico(historico)
    mensagens.append({"role": "user", "content": json.dumps(contexto, ensure_ascii=False) + "\n" + mensagem})

    def chamar(msgs, sem):
        return cliente.messages.create(model=MODELO_BORA, max_tokens=2000, system=SISTEMA, tools=FERRAMENTAS, messages=msgs,
                                       tool_choice={"type": "none"} if sem else {"type": "auto"},
                                       output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}})
    for tentativa in range(3):
        try:
            cliente = cliente or llm.cliente(timeout=30.0)
            resposta = ferramentas.investigar(chamar, mensagens, fontes, passos, saidas, MAX_FERRAMENTAS, NOMES)
        except anthropic.AnthropicError as e:
            print("bora indisponível:", repr(e))
            # O motivo vai na resposta (sem a chave, que nunca aparece no erro): é o que permite diagnosticar no ar.
            return base | {"situacao": "indisponivel", "motivo": f"{type(e).__name__}: {str(e)[:200]}",
                           "resposta": "Não consegui responder agora. Tente de novo."}
        if resposta is None:
            return base | {"situacao": "indisponivel", "motivo": "o modelo recusou ou a resposta passou do tamanho",
                           "resposta": "Não consegui responder agora. Tente de novo."}
        try: dados = json.loads(next(b.text for b in resposta.content if b.type == "text"))
        except (StopIteration, json.JSONDecodeError):
            return base | {"situacao": "indisponivel", "resposta": "Não consegui responder agora. Tente de novo."}
        linhas_reais = {r["servico"] for r in fontes.rotas_encontradas}
        opcoes = [o for o in dados.get("opcoes", []) if o.get("servico") in linhas_reais][:3]   # linha inventada sai
        if not passos and PROMESSA.search(dados.get("resposta", "")) and tentativa < 2:
            mensagens.append({"role": "user", "content": "Você só prometeu consultar. Chame as ferramentas agora e responda com os dados."})
            continue
        problemas = guarda.conferir(dados.get("resposta", ""), saidas, LIMITE_RESPOSTA)
        if not problemas:
            rotas = _limpas(r for r in fontes.rotas_encontradas if r["servico"] in {o["servico"] for o in opcoes})
            blocos = bora_blocos.montar(dados.get("blocos", []), fontes)
            if opcoes and not any(b["tipo"] == "rota" for b in blocos):   # sempre mostra a melhor opção no mapa
                melhor = next((r for r in fontes.rotas_encontradas if r["servico"] == opcoes[0]["servico"]), None)
                bloco = bora_blocos.rota_segura(melhor) if melhor else None
                if bloco: blocos.insert(0, bloco)
            return base | {"situacao": "ok", "resposta": dados["resposta"], "pergunta_de_volta": bool(dados.get("pergunta_de_volta")), "blocos": blocos,
                           "opcoes": opcoes, "rotas": rotas, "modelo": resposta.model}
        mensagens.append({"role": "user", "content": "A conferência automática reprovou a resposta: " + "; ".join(problemas)
                          + ". Corrija usando só números das ferramentas."})
    return base | {"situacao": "texto_reprovado", "opcoes": opcoes,
                   "rotas": _limpas(r for r in fontes.rotas_encontradas if r["servico"] in {o["servico"] for o in opcoes}),
                   "resposta": "Achei estas opções, mas não consegui confirmar os tempos. Confira na tela."}
