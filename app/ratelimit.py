import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request
from .config import settings
from .db import log_event

_hits = defaultdict(deque)
_TRUSTED = {p.strip() for p in settings.TRUSTED_PROXIES.split(",") if p.strip()}


def client_ip(request: Request) -> str:
    """Solo se confía en los encabezados de IP si la conexión viene del proxy autorizado.
    Si alguien llega directo al backend, no puede falsificar su IP."""
    peer = request.client.host if request.client else "-"
    if peer in _TRUSTED:
        fwd = request.headers.get("cf-connecting-ip") or \
              request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        if fwd:
            return fwd[:45]
    return peer


async def hit(name: str, key: str, max_calls: int, window: int):
    """Ventana deslizante en memoria. Lanza 429 si se supera el límite."""
    now = time.monotonic()
    if len(_hits) > 20000:                       # limpieza básica
        for k in [k for k, q in _hits.items() if not q or now - q[-1] > 3600]:
            _hits.pop(k, None)
    q = _hits[(name, key)]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= max_calls:
        await log_event("rate_limit", {"route": name, "ip": key if name.endswith("ip") else "-"})
        raise HTTPException(429, "Demasiadas solicitudes, espera un momento",
                            headers={"Retry-After": str(window)})
    q.append(now)


def limit(name: str, max_calls: int, window: int):
    """Dependencia de FastAPI: límite por IP."""
    async def dep(request: Request):
        await hit(name + "-ip", client_ip(request), max_calls, window)
    return dep
