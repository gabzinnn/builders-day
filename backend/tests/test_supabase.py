"""Guard exige papel de operador; Registro grava e relê do Supabase (PostgREST falso, sem rede)."""
import io, json
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from app import guards, registro


def resposta(corpo):
    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass
    return R(json.dumps(corpo).encode())


def test_guard_barra_conta_sem_papel(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co"); monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    usuarios = {"tok-op": {"app_metadata": {"papel": "operador"}, "user_metadata": {"nome": "Ana"}},
                "tok-comum": {"app_metadata": {}, "email": "alguem@x.com"}}
    monkeypatch.setattr(guards.urllib.request, "urlopen", lambda req, timeout: resposta(usuarios[req.headers["Authorization"][7:]]))
    guards._sessoes.clear(); guards._acessos.clear()
    req = Request({"type": "http", "client": ("1.2.3.4", 1), "headers": []})
    with pytest.raises(HTTPException) as e: guards.operador(req, "Bearer tok-comum")
    assert e.value.status_code == 403
    with pytest.raises(HTTPException) as e: guards.operador(req, "")
    assert e.value.status_code == 401
    assert guards.operador(req, "Bearer tok-op") == "Ana (time)"


def test_registro_no_supabase(monkeypatch, tmp_path):
    banco = {"eventos": [], "triagens": [], "decisoes": []}
    def urlopen(req, timeout):
        nome = req.full_url.split("/rest/v1/")[1].split("?")[0]
        if req.get_method() == "POST": banco[nome].append(json.loads(req.data)); return resposta(None)
        return resposta(banco[nome])
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co"); monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "sr")
    monkeypatch.setattr(registro, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(registro.urllib.request, "urlopen", urlopen)
    r = registro.Registro()
    assert r.banco is not None
    r.salvar_evento({"id_evento": "e1", "detectado_em": "2026-01-03T14:08:40Z", "tipo": "buraco", "servico": "371",
                     "id_veiculo": "", "stop_id": "S1", "descricao": "d", "evidencia": "ev", "confianca": 0.7, "modelo_detector": "m"})
    r.salvar_triagem({"id_evento": "e1", "situacao": "ok", "parecer": {"recomendacao": "avisar"}, "passos": []})
    assert banco["eventos"][0]["id_veiculo"] is None and banco["triagens"][0]["dados"]["situacao"] == "ok"
    relido = registro.Registro()   # outro deploy: relê do Supabase, não do disco
    assert relido.eventos["e1"]["id_veiculo"] == "" and relido.triagens["e1"]["parecer"]["recomendacao"] == "avisar"
