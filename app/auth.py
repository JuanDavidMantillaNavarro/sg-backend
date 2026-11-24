from datetime import timedelta
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError
from .db import db, log_event, now
from .security import hash_pw, make_token, verify_pw

router = APIRouter(prefix="/auth", tags=["auth"])

class Creds(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    password: str = Field(min_length=8, max_length=72)

@router.post("/register", status_code=201)
async def register(c: Creds):
    try:
        await db.users.insert_one({"username": c.username.lower(), "pw": hash_pw(c.password),
                                   "created": now(), "fails": 0, "locked_until": None})
    except DuplicateKeyError:
        raise HTTPException(409, "Usuario no disponible")
    return {"ok": True}

@router.post("/login")
async def login(c: Creds, request: Request):
    ip = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for") \
         or request.client.host
    name = c.username.lower()
    u = await db.users.find_one({"username": name})
    if u and u.get("locked_until") and u["locked_until"] > now():
        await log_event("login_locked", {"username": name, "ip": ip})
        raise HTTPException(429, "Cuenta bloqueada temporalmente")
    if not u or not verify_pw(u["pw"], c.password):
        if u:
            fails = u.get("fails", 0) + 1
            upd = {"fails": fails}
            if fails >= 5:
                upd = {"fails": 0, "locked_until": now() + timedelta(minutes=5)}
            await db.users.update_one({"_id": u["_id"]}, {"$set": upd})
        await log_event("login_failed", {"username": name, "ip": ip})
        raise HTTPException(401, "Credenciales inválidas")
    await db.users.update_one({"_id": u["_id"]}, {"$set": {"fails": 0, "locked_until": None}})
    return {"token": make_token(str(u["_id"]), name), "username": name}
