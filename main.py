from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, HTTPException

from app.auth import router as auth_router
from app.config import settings
from app.db import init_indexes
from app.rooms import router as rooms_router
from app.security import current_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_indexes()
    yield


# Sin /docs, /redoc ni /openapi.json: no se publica el mapa de la API
app = FastAPI(title="sg-backend", lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None)

app.include_router(auth_router)
app.include_router(rooms_router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ai/ping")
async def ai_ping(u=Depends(current_user)):
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r = await c.get(f"{settings.OLLAMA_URL}/api/tags")
            r.raise_for_status()
        return {"sg_ai": "reachable"}
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="sg-ai no disponible")
