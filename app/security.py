import time
import jwt
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .config import settings

ph = PasswordHasher()
bearer = HTTPBearer(auto_error=False)

def hash_pw(p: str) -> str:
    return ph.hash(p)

def verify_pw(h: str, p: str) -> bool:
    try:
        return ph.verify(h, p)
    except Exception:
        return False

def make_token(uid: str, username: str) -> str:
    t = int(time.time())
    return jwt.encode({"sub": uid, "usr": username, "iat": t,
                       "exp": t + settings.JWT_MINUTES * 60},
                      settings.JWT_SECRET, algorithm="HS256")

async def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer)):
    if not cred:
        raise HTTPException(401, "No autenticado")
    try:
        d = jwt.decode(cred.credentials, settings.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Token inválido")
    return {"uid": d["sub"], "username": d["usr"]}
