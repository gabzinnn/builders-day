"""Camada de provedor (app/llm.py): escolha por variável, chave faltando, limite e o adaptador do Gemini.

Nenhum teste chama a API de verdade: o urlopen é trocado por um falso.
"""
import io
import json
import urllib.error

import pytest

from app import llm


@pytest.fixture(autouse=True)
def _sem_vertex(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)


class RespostaFalsa(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): pass


def gemini_falso(monkeypatch, respostas):
    """Troca o urlopen: devolve as respostas em ordem e guarda cada pedido (corpo e cabeçalhos)."""
    pedidos = []

    def urlopen(req, timeout):
        pedidos.append({"url": req.full_url, "corpo": json.loads(req.data), "cabecalhos": dict(req.header_items())})
        r = respostas.pop(0)
        if isinstance(r, Exception): raise r
        return RespostaFalsa(json.dumps(r).encode())
    monkeypatch.setattr(llm.urllib.request, "urlopen", urlopen)
    return pedidos


def test_padrao_e_claude_e_modelos_diferentes(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert llm.provedor() == "claude"
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    assert llm.modelo("triagem") != llm.modelo("revisor")   # o desafio pede modelos diferentes
    monkeypatch.setenv("GEMINI_MODELO_REVISOR", "outro")
    assert llm.modelo("revisor") == "outro"


def test_sem_chave_diz_qual_falta(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert "GEMINI_API_KEY" in llm.motivo_indisponivel()
    assert llm.situacao()["disponivel"] is False
    monkeypatch.setenv("GEMINI_API_KEY", "segredo")
    assert llm.motivo_indisponivel() is None
    assert "segredo" not in json.dumps(llm.situacao())


def test_triagem_sem_chave_do_gemini_fica_indisponivel_com_motivo(monkeypatch):
    from app.triagem.agente import triar
    from tests.test_triagem import EVENTO, FontesTeste
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    t = triar(EVENTO, FontesTeste())
    assert t.situacao == "indisponivel" and "GEMINI_API_KEY" in t.motivo


def test_loop_de_ferramentas_ida_e_volta(monkeypatch):
    pedidos = gemini_falso(monkeypatch, [
        {"candidates": [{"content": {"parts": [{"functionCall": {"name": "ver", "args": {"x": 1}}, "thoughtSignature": "sig"}]},
                         "finishReason": "STOP"}], "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2}},
        {"candidates": [{"content": {"parts": [{"text": "pensando", "thought": True}, {"text": '```json\n{"ok": true}\n```'}]},
                         "finishReason": "STOP"}], "modelVersion": "gemini-x"},
    ])
    c = llm.Gemini("segredo")
    ferramentas = [{"name": "ver", "description": "d", "cache_control": {"type": "ephemeral"},
                    "input_schema": {"type": "object", "properties": {"x": {"type": "integer"}}, "additionalProperties": False}}]
    formato = {"format": {"type": "json_schema", "schema": {"type": "object", "properties": {"ok": {"type": "boolean"}}}}}
    msgs = [{"role": "user", "content": "oi"}]
    r = c.messages.create(model="m", max_tokens=100, system="s", tools=ferramentas, messages=msgs, output_config=formato)
    assert r.stop_reason == "tool_use" and r.content[0].name == "ver" and r.content[0].input == {"x": 1}
    assert r.usage.input_tokens == 10
    msgs += [{"role": "assistant", "content": r.content},
             {"role": "user", "content": [{"type": "tool_result", "tool_use_id": r.content[0].id, "content": '{"v": 2}'},
                                          {"type": "text", "text": "e agora?"}]}]
    r2 = c.messages.create(model="m", max_tokens=100, system="s", tools=ferramentas, messages=msgs, output_config=formato,
                           tool_choice={"type": "none"})
    assert r2.stop_reason == "end_turn" and json.loads(r2.content[0].text) == {"ok": True} and r2.model == "gemini-x"
    # chave só no cabeçalho
    assert "segredo" not in pedidos[0]["url"] and pedidos[0]["cabecalhos"].get("X-goog-api-key") == "segredo"
    # ferramenta traduzida, sem additionalProperties; com ferramentas ativas o JSON é pedido no texto do sistema
    decl = pedidos[0]["corpo"]["tools"][0]["functionDeclarations"][0]
    assert decl["name"] == "ver" and "additionalProperties" not in decl["parametersJsonSchema"]
    assert "responseJsonSchema" not in pedidos[0]["corpo"]["generationConfig"]
    # volta: assinatura preservada, resposta da ferramenta pelo nome, papéis traduzidos
    conteudos = pedidos[1]["corpo"]["contents"]
    assert [c["role"] for c in conteudos] == ["user", "model", "user"]
    assert conteudos[1]["parts"][0]["thoughtSignature"] == "sig"
    assert conteudos[2]["parts"][0]["functionResponse"] == {"name": "ver", "response": {"v": 2}}
    # sem ferramentas ativas: JSON garantido pelo esquema
    assert pedidos[1]["corpo"]["toolConfig"]["functionCallingConfig"]["mode"] == "NONE"
    assert "responseJsonSchema" in pedidos[1]["corpo"]["generationConfig"]


def test_ferramenta_obrigatoria_vira_any(monkeypatch):
    pedidos = gemini_falso(monkeypatch, [{"candidates": [{"content": {"parts": [
        {"functionCall": {"name": "escolher", "args": {"analise": "boletim"}}}]}}]}])
    r = llm.Gemini("k").messages.create(model="m", max_tokens=10, tools=[{"name": "escolher", "input_schema": {"type": "object"}}],
                                        tool_choice={"type": "tool", "name": "escolher"}, messages=[{"role": "user", "content": "x"}])
    assert r.content[0].input["analise"] == "boletim"
    assert pedidos[0]["corpo"]["toolConfig"]["functionCallingConfig"] == {"mode": "ANY", "allowedFunctionNames": ["escolher"]}


def test_sem_credito_vira_erro_claro_sem_chave(monkeypatch):
    erro = urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(b'{"error": {"message": "quota"}}'))
    gemini_falso(monkeypatch, [erro])
    with pytest.raises(llm.ErroLLM) as e:
        llm.Gemini("segredo").messages.create(model="m", messages=[{"role": "user", "content": "x"}])
    assert "sem crédito" in str(e.value) and "segredo" not in str(e.value)
    import anthropic
    assert isinstance(e.value, anthropic.AnthropicError)   # os except antigos pegam


def test_bloqueio_vira_recusa(monkeypatch):
    gemini_falso(monkeypatch, [{"promptFeedback": {"blockReason": "SAFETY"}}])
    r = llm.Gemini("k").messages.create(model="m", messages=[{"role": "user", "content": "x"}])
    assert r.stop_reason == "refusal" and r.content == []


def test_limite_por_hora(monkeypatch):
    monkeypatch.setenv("LLM_MAX_CHAMADAS_HORA", "1")
    monkeypatch.setattr(llm, "_chamadas", [])
    gemini_falso(monkeypatch, [{"candidates": [{"content": {"parts": [{"text": "a"}]}}]}])
    c = llm.Gemini("k")
    c.messages.create(model="m", messages=[{"role": "user", "content": "x"}])
    with pytest.raises(llm.ErroLLM, match="limite"):
        c.messages.create(model="m", messages=[{"role": "user", "content": "x"}])


def test_vertex_e_404_sem_preview(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "proj")
    erro = urllib.error.HTTPError("u", 404, "x", {}, io.BytesIO(b"{}"))
    pedidos = gemini_falso(monkeypatch, [erro, {"candidates": [{"content": {"parts": [{"text": "a"}]}}]}])
    r = llm.Gemini("k").messages.create(model="g-3-preview", messages=[{"role": "user", "content": "x"}])
    assert r.content[0].text == "a"
    assert "aiplatform.googleapis.com/v1/projects/proj/" in pedidos[0]["url"] and "g-3-preview" in pedidos[0]["url"]
    assert "/models/g-3:generateContent" in pedidos[1]["url"]
