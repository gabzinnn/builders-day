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
