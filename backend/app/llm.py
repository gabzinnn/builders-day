"""Provedor de IA (D-012): Claude ou Gemini, escolhido por variável de ambiente.

Todo lugar que chama um modelo de linguagem (triagem, revisor, Bora, Pergunte aos dados) pede o cliente aqui:

    from app import llm
    if llm.motivo_indisponivel(): ...           # sem chave: cai no fallback por regras e avisa na tela
    cliente = llm.cliente(timeout=30.0)
    resposta = cliente.messages.create(model=llm.modelo("triagem"), ...)

O cliente tem sempre a forma da API da Anthropic (messages.create, blocos "text" e "tool_use", stop_reason,
usage). No Gemini, um adaptador traduz o pedido e a resposta. Assim o resto do código não muda.

Variáveis (valores só no Railway, nunca no Git):
  LLM_PROVIDER            claude (padrão) ou gemini
  ANTHROPIC_API_KEY       chave do Claude
  GEMINI_API_KEY          chave do Gemini (AI Studio, pré-pago)
  GOOGLE_CLOUD_PROJECT    opcional: com ele, a mesma chave vai para o Vertex AI (modo express, créditos do Google Cloud)
  GEMINI_MODELO_TRIAGEM   padrão gemini-3.6-flash
  GEMINI_MODELO_REVISOR   padrão gemini-3.5-flash-lite (modelo DIFERENTE da triagem, como o desafio pede)
  GEMINI_MODELO_BORA, GEMINI_MODELO_PREFEITURA   padrão gemini-3.5-flash-lite
  LLM_MAX_CHAMADAS_HORA   limite de chamadas por hora no servidor, somando tudo (padrão 400)
"""
import json
import os
import threading
import time
import uuid
from types import SimpleNamespace

import urllib.error
import urllib.request

import anthropic


class ErroLLM(anthropic.AnthropicError):
    """Erro do provedor. É subclasse do erro da Anthropic para os `except anthropic.AnthropicError` já pegarem."""


# Modelo por papel e provedor. Os do Claude mantêm as variáveis antigas (MODELO_TRIAGEM etc.).
_MODELOS = {
    "claude": {"triagem": ("MODELO_TRIAGEM", "claude-sonnet-5-5"), "revisor": ("MODELO_REVISOR", "claude-haiku-5-5"),
               "bora": ("MODELO_BORA", "claude-haiku-5-5"), "prefeitura": ("MODELO_PREFEITURA", "claude-haiku-5-5")},
    "gemini": {"triagem": ("GEMINI_MODELO_TRIAGEM", "gemini-3.6-flash"),
               "revisor": ("GEMINI_MODELO_REVISOR", "gemini-3.5-flash-lite"),
               "bora": ("GEMINI_MODELO_BORA", "gemini-3.5-flash-lite"),
               "prefeitura": ("GEMINI_MODELO_PREFEITURA", "gemini-3.5-flash-lite")},
}


def provedor() -> str:
    p = os.getenv("LLM_PROVIDER", "claude").strip().lower()
    return p if p in _MODELOS else "claude"


def modelo(papel: str) -> str:
    variavel, padrao = _MODELOS[provedor()][papel]
    return os.getenv(variavel) or padrao


def motivo_indisponivel() -> str | None:
    """None se dá para chamar o modelo; senão, um texto claro para a tela e para o log (sem a chave)."""
    if provedor() == "gemini":
        if not os.getenv("GEMINI_API_KEY"):
            return "IA desligada: LLM_PROVIDER=gemini, mas GEMINI_API_KEY não está configurada no servidor"
    elif not (os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")):
        return "IA desligada: ANTHROPIC_API_KEY não está configurada no servidor"
    return None


def situacao() -> dict:
    """Para o /saude: qual provedor, quais modelos, se tem chave. Nunca devolve a chave."""
    return {"provedor": provedor(), "modelos": {p: modelo(p) for p in _MODELOS["claude"]},
            "disponivel": motivo_indisponivel() is None, "motivo": motivo_indisponivel(),
            "chamadas_ultima_hora": len(_chamadas), "limite_por_hora": _limite()}


# ---------- limite de chamadas (custo) ----------
_chamadas: list[float] = []
_trava = threading.Lock()


def _limite() -> int:
    try: return int(os.getenv("LLM_MAX_CHAMADAS_HORA", "400"))
    except ValueError: return 400


def _contar():
    with _trava:
        agora = time.time()
        _chamadas[:] = [t for t in _chamadas if agora - t < 3600]
        if len(_chamadas) >= _limite():
            raise ErroLLM("limite de chamadas à IA por hora atingido no servidor (LLM_MAX_CHAMADAS_HORA)")
        _chamadas.append(agora)


class _Mensagens:
    def __init__(self, criar): self._criar = criar

    def create(self, **pedido):
        _contar()
        return self._criar(**pedido)


class _ClaudeComLimite:
    """O cliente da Anthropic, só com o contador de chamadas na frente."""
    def __init__(self, timeout):
        self._c = anthropic.Anthropic(timeout=timeout, max_retries=1)
        self.messages = _Mensagens(self._c.messages.create)
        self.beta = SimpleNamespace(messages=_Mensagens(self._c.beta.messages.create))


def cliente(timeout: float = 30.0):
    """Cliente com a forma da API da Anthropic, do provedor escolhido em LLM_PROVIDER."""
    if provedor() == "gemini":
        return Gemini(os.getenv("GEMINI_API_KEY", ""), timeout)
    return _ClaudeComLimite(timeout)


# ---------- adaptador Gemini (REST generateContent) ----------
URL_GEMINI = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
URL_VERTEX = ("https://aiplatform.googleapis.com/v1/projects/{projeto}/locations/global/publishers/google/models/"
              "{modelo}:generateContent?key={chave}")


def _bloco(**campos): return SimpleNamespace(**campos)


def _campo(b, nome, padrao=None):
    return b.get(nome, padrao) if isinstance(b, dict) else getattr(b, nome, padrao)


def _sem_cercas(texto: str) -> str:
    """Tira ```json ... ``` que o modelo às vezes põe em volta do JSON."""
    t = texto.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else ""
        if t.rstrip().endswith("```"): t = t.rstrip()[:-3]
    return t.strip()


def _schema_gemini(s):
    """O Gemini aceita JSON Schema, mas recusa alguns campos que a Anthropic aceita."""
    if isinstance(s, dict):
        return {k: _schema_gemini(v) for k, v in s.items() if k not in ("additionalProperties", "$schema")}
    if isinstance(s, list): return [_schema_gemini(v) for v in s]
    return s


class Gemini:
    """Traduz messages.create (forma Anthropic) para o generateContent do Gemini e a resposta de volta."""

    def __init__(self, chave: str, timeout: float = 30.0):
        if not chave: raise ErroLLM("GEMINI_API_KEY não configurada")
        self._chave, self._timeout = chave, timeout
        self.messages = _Mensagens(self._criar)
        self.beta = SimpleNamespace(messages=_Mensagens(self._criar_beta))

    def _criar_beta(self, betas=None, fallbacks=None, **pedido):   # recursos beta da Anthropic não existem aqui
        return self._criar(**pedido)

    def _conteudos(self, messages):
        nomes = {}   # tool_use_id -> nome da ferramenta (o Gemini devolve a resposta pelo nome)
        saida = []
        for m in messages:
            papel = "model" if m["role"] == "assistant" else "user"
            partes = []
            conteudo = m["content"]
            if isinstance(conteudo, str):
                partes.append({"text": conteudo})
            else:
                for b in conteudo:
                    tipo = _campo(b, "type")
                    if tipo == "text" and _campo(b, "text"):
                        partes.append({"text": _campo(b, "text")})
                    elif tipo == "tool_use":
                        nomes[_campo(b, "id")] = _campo(b, "name")
                        parte = {"functionCall": {"name": _campo(b, "name"), "args": _campo(b, "input") or {}}}
                        if _campo(b, "assinatura"): parte["thoughtSignature"] = _campo(b, "assinatura")
                        partes.append(parte)
                    elif tipo == "tool_result":
                        c = _campo(b, "content")
                        if isinstance(c, list): c = "".join(_campo(x, "text", "") for x in c)
                        try: valor = json.loads(c)
                        except (TypeError, ValueError): valor = c
                        if not isinstance(valor, dict): valor = {"resultado": valor}
                        partes.append({"functionResponse": {"name": nomes.get(_campo(b, "tool_use_id"), "ferramenta"),
                                                            "response": valor}})
            if not partes: continue
            if saida and saida[-1]["role"] == papel: saida[-1]["parts"].extend(partes)
            else: saida.append({"role": papel, "parts": partes})
        return saida

    def _criar(self, model, messages, max_tokens=1024, system=None, tools=None, tool_choice=None,
               output_config=None, **_ignorado):
        escolha = (tool_choice or {}).get("type", "auto")
        ferramentas_ativas = bool(tools) and escolha != "none"
        corpo = {"contents": self._conteudos(messages),
                 "generationConfig": {"maxOutputTokens": max(int(max_tokens), 4096)}}   # o raciocínio também gasta
        sistema = system or ""
        formato = (output_config or {}).get("format") or {}
        if formato.get("type") == "json_schema":
            if ferramentas_ativas:   # JSON obrigatório + ferramentas só funciona em parte dos modelos: pede no texto
                sistema += ("\n\nQuando não for chamar ferramenta, responda APENAS um JSON válido, sem texto em volta, "
                            "neste esquema:\n" + json.dumps(formato["schema"], ensure_ascii=False))
            else:
                corpo["generationConfig"] |= {"responseMimeType": "application/json",
                                              "responseJsonSchema": _schema_gemini(formato["schema"])}
        if sistema: corpo["systemInstruction"] = {"parts": [{"text": sistema}]}
        if tools:
            corpo["tools"] = [{"functionDeclarations": [
                {"name": t["name"], "description": t.get("description", ""),
                 "parametersJsonSchema": _schema_gemini(t.get("input_schema", {"type": "object"}))} for t in tools]}]
            modo = {"none": "NONE", "auto": "AUTO", "any": "ANY", "tool": "ANY"}.get(escolha, "AUTO")
            config = {"mode": modo}
            if escolha == "tool": config["allowedFunctionNames"] = [tool_choice["name"]]
            corpo["toolConfig"] = {"functionCallingConfig": config}
        dados = self._post(model, corpo)
        if dados is None and model.endswith("-preview"):   # no Vertex, "-preview" fora da lista dá 404
            dados = self._post(model.removesuffix("-preview"), corpo)
        if dados is None: raise ErroLLM(f"Gemini 404: modelo {model} não existe (ajuste GEMINI_MODELO_*)")
        return self._resposta(dados, model, ferramentas_ativas)

    def _post(self, model, corpo):
        """Faz o pedido. Devolve o JSON, None se o modelo não existe (404), ou levanta ErroLLM claro e sem a chave."""
        projeto = os.getenv("GOOGLE_CLOUD_PROJECT")
        if projeto:   # Vertex express: a chave vai na query, como na documentação; a URL nunca é registrada em log
            url, cabecalhos = URL_VERTEX.format(projeto=projeto, modelo=model, chave=self._chave), {}
        else:         # AI Studio: chave só no cabeçalho
            url, cabecalhos = URL_GEMINI.format(modelo=model), {"x-goog-api-key": self._chave}
        pedido = urllib.request.Request(url, data=json.dumps(corpo).encode(), method="POST",
                                        headers={"Content-Type": "application/json", **cabecalhos})
        try:
            with urllib.request.urlopen(pedido, timeout=self._timeout) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            try: detalhe = json.load(e).get("error", {}).get("message", "")[:200].replace(self._chave, "***")
            except (ValueError, OSError, AttributeError): detalhe = ""
            motivo = {400: "pedido recusado", 401: "chave inválida", 403: "chave sem permissão ou API desligada",
                      429: "sem crédito ou limite de uso do Gemini"}.get(e.code, "erro do Gemini")
            raise ErroLLM(f"Gemini {e.code}: {motivo}. {detalhe}".strip()) from None
        except (OSError, ValueError) as e:   # rede, tempo esgotado, resposta que não é JSON
            raise ErroLLM(f"Gemini fora do ar ou lento: {type(e).__name__}") from None

    def _resposta(self, dados, model, ferramentas_ativas):
        candidatos = dados.get("candidates") or []
        if not candidatos:   # bloqueado pelo filtro de segurança
            return _bloco(content=[], stop_reason="refusal", model=model, usage=_bloco(input_tokens=0, output_tokens=0))
        c = candidatos[0]
        textos, blocos = [], []
        for p in (c.get("content") or {}).get("parts", []):
            if p.get("thought"): continue
            if "functionCall" in p:
                fc = p["functionCall"]
                blocos.append(_bloco(type="tool_use", id="toolu_" + uuid.uuid4().hex[:16], name=fc["name"],
                                     input=fc.get("args") or {}, assinatura=p.get("thoughtSignature")))
            elif p.get("text"):
                textos.append(p["text"])
        if textos:
            texto = "".join(textos)
            blocos.insert(0, _bloco(type="text", text=_sem_cercas(texto)))
        fim = c.get("finishReason", "STOP")
        if any(b.type == "tool_use" for b in blocos): parada = "tool_use"
        elif fim == "MAX_TOKENS": parada = "max_tokens"
        elif fim in ("SAFETY", "RECITATION", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII"): parada = "refusal"
        else: parada = "end_turn"
        uso = dados.get("usageMetadata") or {}
        return _bloco(content=blocos, stop_reason=parada, model=dados.get("modelVersion") or model,
                      usage=_bloco(input_tokens=uso.get("promptTokenCount", 0),
                                   output_tokens=uso.get("candidatesTokenCount", 0)))
