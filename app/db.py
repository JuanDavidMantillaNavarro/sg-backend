from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from .config import settings
from .applog import audit

client = AsyncIOMotorClient(
    host=settings.MONGO_HOST, port=settings.MONGO_PORT,
    username=settings.MONGO_USER, password=settings.MONGO_PASS,
    authSource=settings.MONGO_DB, tz_aware=True, serverSelectionTimeoutMS=5000)
db = client[settings.MONGO_DB]

def now():
    return datetime.now(timezone.utc)

async def init_indexes():
    await db.login_attempts.create_index("expires_at", expireAfterSeconds=0)
    await db.login_attempts.create_index("key")
    await db.users.create_index("username", unique=True)
    await db.rooms.create_index("code", unique=True)
    await db.rooms.create_index("expires_at", expireAfterSeconds=0)
    await db.messages.create_index([("room", 1), ("seq", 1)])
    await db.messages.create_index("expires_at", expireAfterSeconds=0)
    await db.security_events.create_index("ts")

async def log_event(kind: str, data: dict):
    await db.security_events.insert_one({"kind": kind, "ts": now(), "data": data})
    audit(kind, data)
