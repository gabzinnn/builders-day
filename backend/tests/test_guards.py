"""Guards dos endpoints (docs/seguranca-lgpd.md): nega por padrão e não guarda dado pessoal.

O Supabase Auth é falso (urlopen trocado por uma função): nenhum teste usa rede ou chave real.
"""
import io, json, urllib.error

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app import guards


def _pedido(ip="1.2.3.4"):
    return Request({"type": "http", "client": (ip, 1), "headers": []})


def _resposta(corpo):
    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass
    return R(json.dumps(corpo).encode())


@pytest.fixture
def supabase(monkeypatch):
    """Supabase configurado; `chamadas` conta quantas vezes o servidor de login foi consultado."""
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    guards._sessoes.clear(); guards._contas.clear(); guards._acessos.clear()
    usuarios = {"tok-op": {"id": "u1", "app_metadata": {"papel": "operador"}, "email": "ana.souza@prefeitura.rio"},
                "tok-cidadao": {"id": "u2", "app_metadata": {}, "email": "joao@x.com"}}
    chamadas = []

    def urlopen(req, timeout):
        chamadas.append(req.full_url)
        token = req.headers["Authorization"][7:]
        if token not in usuarios:
            raise urllib.error.HTTPError(req.full_url, 401, "invalid", {}, None)
        return _resposta(usuarios[token])

    monkeypatch.setattr(guards.urllib.request, "urlopen", urlopen)
    return chamadas


def _status(funcao, *args):
    with pytest.raises(HTTPException) as erro:
        funcao(*args)
    return erro.value.status_code


def test_operador_sem_token_recebe_401(supabase):
    assert _status(guards.operador, _pedido(), "") == 401


def test_operador_com_token_invalido_recebe_401(supabase):
    assert _status(guards.operador, _pedido(), "Bearer forjado") == 401


def test_conta_comum_nao_entra_na_area_do_operador(supabase):
    """Quem se cadastrou sozinho não tem app_metadata.papel = operador: 403."""
    assert _status(guards.operador, _pedido(), "Bearer tok-cidadao") == 403


def test_sem_supabase_configurado_o_servidor_nega_com_503(monkeypatch):
    """Nega por padrão: sem configuração ninguém entra (nem passa direto)."""
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    assert _status(guards.operador, _pedido(), "Bearer tok-op") == 503
    assert _status(guards.cidadao, _pedido(), "Bearer tok-op") == 503


def test_rotulo_do_operador_nao_expoe_o_email(supabase):
    """LGPD: guardamos só um apelido curto, nunca o e-mail completo."""
    rotulo = guards.operador(_pedido(), "Bearer tok-op")
    assert rotulo == "ana.souza (time)"
    assert "@" not in rotulo


def test_login_conferido_fica_em_cache_por_um_minuto(supabase):
    """Duas chamadas seguidas com o mesmo token consultam o Supabase uma vez só."""
    guards.operador(_pedido(), "Bearer tok-op")
    guards.operador(_pedido(), "Bearer tok-op")
    assert len(supabase) == 1


def test_cidadao_recebe_so_o_id_da_conta(supabase):
    """A conta do passageiro devolve o id, sem e-mail."""
    assert guards.cidadao(_pedido(), "Bearer tok-cidadao") == "u2"
    assert _status(guards.cidadao, _pedido(), "") == 401


def test_supabase_fora_do_ar_responde_503(monkeypatch, supabase):
    def fora(req, timeout): raise urllib.error.URLError("sem rede")
    monkeypatch.setattr(guards.urllib.request, "urlopen", fora)
    assert _status(guards.operador, _pedido(), "Bearer tok-op") == 503


def test_limite_de_consultas_por_ip(monkeypatch):
    """Passou de LIMITE_POR_MINUTO no mesmo IP: 429. Outro IP segue livre."""
    guards._acessos.clear()
    monkeypatch.setattr(guards, "LIMITE_POR_MINUTO", 3)
    for _ in range(3):
        guards.rate_limit(_pedido("9.9.9.9"))
    assert _status(guards.rate_limit, _pedido("9.9.9.9")) == 429
    guards.rate_limit(_pedido("8.8.8.8"))
