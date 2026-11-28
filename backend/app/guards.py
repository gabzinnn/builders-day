"""Guards dos endpoints (ver docs/seguranca-lgpd.md)."""
import time, collections
from fastapi import HTTPException, Request

LIMITE_POR_MINUTO = 60
_acessos = collections.defaultdict(collections.deque)


def rate_limit(request: Request):
    """Limite por IP para endpoints públicos. ponytail: em memória, por processo; Redis se houver mais de uma réplica."""
    ip = request.client.host if request.client else "?"
    agora = time.monotonic(); fila = _acessos[ip]
    while fila and agora - fila[0] > 60: fila.popleft()
    if len(fila) >= LIMITE_POR_MINUTO:
        raise HTTPException(429, "Muitas consultas. Tente de novo em um minuto.")
    fila.append(agora)


# --- Operador (docs/seguranca-lgpd.md: autenticação obrigatória nas rotas do operador) ---
import json, os, urllib.error, urllib.request
from fastapi import Header

_sessoes: dict[str, tuple[float, str]] = {}   # token -> (validade, rótulo do operador)


def _rotulo(usuario: dict) -> str:
    """Só um identificador curto ("Ana (time)"), nunca o e-mail completo (LGPD: colete o mínimo)."""
    nome = (usuario.get("user_metadata") or {}).get("nome") or (usuario.get("email") or "operador").split("@")[0]
    return f"{nome[:40]} (time)"


def operador(request: Request, authorization: str = Header(default="")) -> str:
    """Confere o token do Supabase Auth em {SUPABASE_URL}/auth/v1/user. Nega por padrão."""
    rate_limit(request)
    url, chave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_ANON_KEY")
    if not url or not chave: raise HTTPException(503, "Login do operador não configurado no servidor.")
    if not authorization.startswith("Bearer "): raise HTTPException(401, "Entre com a conta de operador.")
    token = authorization[7:]
    validade, rotulo = _sessoes.get(token, (0, ""))
    if validade > time.monotonic(): return rotulo
    pedido = urllib.request.Request(f"{url.rstrip('/')}/auth/v1/user", headers={"apikey": chave, "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(pedido, timeout=10) as r: usuario = json.load(r)
    except urllib.error.HTTPError: raise HTTPException(401, "Sessão inválida ou expirada. Entre de novo.")
    except (urllib.error.URLError, TimeoutError): raise HTTPException(503, "Não foi possível conferir o login agora.")
    # Operador = conta com app_metadata.papel = "operador". Só a service role muda app_metadata,
    # então quem se cadastrar sozinho no Supabase não entra.
    if (usuario.get("app_metadata") or {}).get("papel") != "operador": raise HTTPException(403, "Esta conta não é de operador.")
    rotulo = _rotulo(usuario)
    if len(_sessoes) > 1000: _sessoes.clear()
    _sessoes[token] = (time.monotonic() + 60, rotulo)
    return rotulo


# --- Passageiro com conta (opcional; docs/seguranca-lgpd.md) ---
_contas: dict[str, tuple[float, str]] = {}   # token -> (validade, user_id)


def cidadao(request: Request, authorization: str = Header(default="")) -> str:
    """Qualquer conta logada no Supabase Auth. Devolve só o id da conta (nada de e-mail no nosso banco)."""
    rate_limit(request)
    url, chave = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_ANON_KEY")
    if not url or not chave: raise HTTPException(503, "Contas não configuradas no servidor.")
    if not authorization.startswith("Bearer "): raise HTTPException(401, "Entre na sua conta.")
    token = authorization[7:]
    validade, user_id = _contas.get(token, (0, ""))
    if validade > time.monotonic(): return user_id
    pedido = urllib.request.Request(f"{url.rstrip('/')}/auth/v1/user", headers={"apikey": chave, "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(pedido, timeout=10) as r: usuario = json.load(r)
    except urllib.error.HTTPError: raise HTTPException(401, "Sessão inválida ou expirada. Entre de novo.")
    except (urllib.error.URLError, TimeoutError): raise HTTPException(503, "Não foi possível conferir o login agora.")
    if len(_contas) > 1000: _contas.clear()
    _contas[token] = (time.monotonic() + 60, usuario["id"])
    return usuario["id"]
