import logging, re
from datetime import datetime

_log = logging.getLogger("turing_auth")
_log.setLevel(logging.INFO)
_h = logging.FileHandler("/var/log/turing-game/auth.log")
_h.setFormatter(logging.Formatter("%(message)s"))
_log.addHandler(_h)

def _c(v) -> str:
    # sin espacios ni saltos de línea: evita inyección de líneas falsas en el log
    return re.sub(r"[^\w.:@-]", "_", str(v if v not in (None, "") else "-"))[:64]

AUTH_EVENTS = {"login_failed": "TURING_AUTH_FAILED", "login_locked": "TURING_AUTH_LOCKED"}

def audit(event: str, data: dict):
    tag = AUTH_EVENTS.get(event)
    if not tag:
        return
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user = data.get("username") or data.get("user")
    _log.info("%s %s user=%s ip=%s", ts, tag, _c(user), _c(data.get("ip")))
