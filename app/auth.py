from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError
from .db import db, log_event, now
from .ratelimit import client_ip, limit
from .security import hash_pw, make_token, verify_pw

router = APIRouter(prefix="/auth", tags=["auth"])


class Creds(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    password: str = Field(min_length=8, max_length=72)


@router.post("/register", status_code=201, dependencies=[Depends(limit("register", 5, 300))])
async def register(c: Creds):
    try:
        await db.users.insert_one({"username": c.username.lower(), "pw": hash_pw(c.password),
                                   "created": now()})
    except DuplicateKeyError:
        raise HTTPException(409, "Usuario no disponible")
    return {"ok": True}


@router.post("/login", dependencies=[Depends(limit("login", 20, 60))])
async def login(c: Creds, request: Request):
    ip = client_ip(request)
    name = c.username.lower()
    key = f"{name}|{ip}"

    recent = await db.login_attempts.count_documents(
        {"key": key, "ts": {"$gt": now() - timedelta(minutes=5)}})
    if recent >= 5:
        await log_event("login_locked", {"username": name, "ip": ip})
        raise HTTPException(429, "Demasiados intentos, espera unos minutos")

    u = await db.users.find_one({"username": name})
    if not u or not verify_pw(u["pw"], c.password):
        await db.login_attempts.insert_one(
            {"key": key, "ts": now(), "expires_at": now() + timedelta(minutes=15)})
        await log_event("login_failed", {"username": name, "ip": ip})
        raise HTTPException(401, "Credenciales inválidas")

    await db.login_attempts.delete_many({"key": key})
    return {"token": make_token(str(u["_id"]), name), "username": name}
