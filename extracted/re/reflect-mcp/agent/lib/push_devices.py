# @scry.entry
# id: code.push-devices-store~b7dd2c66
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:push-notifications", "push-notifications", "topic:device-tokens", "device-tokens", "topic:ios", "ios", "scope:lib", "lib"]
# summary: >
#   The box's store of iPhone push tokens, per user. One JSON file,
#   agent/runtime/state/push-devices.json, {users: {email: {token:
#   {added, seen}}}}, written atomically under a lock. add() registers or
#   refreshes a token, remove() drops one (a token Apple reports dead, or
#   the app signing out), tokens() lists a user's. A token is a 64+ hex
#   character string; anything else is refused. Also: device token,
#   push-devices.json, register device, APNs token storage, per-user
#   tokens, drop dead token.
# rationale: >
#   A push needs the user's device token on the box; this keeps tokens
#   per user and in one file, apart from the notification switches, so
#   email settings and device registration cannot affect each other.
# applies: >
#   registering a device for push, dropping a dead token, listing a
#   user's devices, changing where tokens are kept
# seeded_questions:
#   - "Where are iOS device tokens stored?"
#   - "How does the box register an iPhone for push?"
#   - "push-devices.json format"
# @scry.entry.end
"""Per-user iPhone push tokens."""
from __future__ import annotations

import re
import threading
import time
from pathlib import Path

_lock = threading.Lock()
TOKEN_RE = re.compile(r"^[0-9a-fA-F]{64,200}$")
MAX_PER_USER = 10


def store_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "push-devices.json"


def _load(root: Path) -> dict:
    import json  # noqa: PLC0415
    try:
        data = json.loads(store_path(root).read_text())
    except (OSError, ValueError):
        return {"users": {}}
    if not isinstance(data, dict) or not isinstance(data.get("users"), dict):
        return {"users": {}}
    return data


def _key(email: str) -> str:
    return email.strip().lower()


def valid_token(token: str) -> bool:
    return bool(TOKEN_RE.match(token or ""))


def add(root: Path, email: str, token: str) -> bool:
    """Register or refresh a token for this user. False when the token
    is not a device token. Keeps the MAX_PER_USER most recently seen."""
    from agent.dashboard.user_settings import write_json_atomic  # noqa: PLC0415
    if not email or not valid_token(token):
        return False
    token = token.lower()
    now = int(time.time())
    with _lock:
        data = _load(root)
        mine = data["users"].setdefault(_key(email), {})
        # A phone moving between accounts belongs to the latest one.
        for other, devs in data["users"].items():
            if other != _key(email):
                devs.pop(token, None)
        entry = mine.get(token) or {"added": now}
        entry["seen"] = now
        mine[token] = entry
        if len(mine) > MAX_PER_USER:
            for old in sorted(mine, key=lambda t: mine[t].get("seen", 0))[:len(mine) - MAX_PER_USER]:
                del mine[old]
        data["users"] = {u: d for u, d in data["users"].items() if d}
        write_json_atomic(store_path(root), data)
    return True


def remove(root: Path, email: str, token: str) -> bool:
    from agent.dashboard.user_settings import write_json_atomic  # noqa: PLC0415
    token = (token or "").lower()
    with _lock:
        data = _load(root)
        mine = data["users"].get(_key(email or ""))
        if not mine or token not in mine:
            return False
        del mine[token]
        data["users"] = {u: d for u, d in data["users"].items() if d}
        write_json_atomic(store_path(root), data)
    return True


def tokens(root: Path, email: str | None) -> list[str]:
    if not email:
        return []
    return sorted(_load(root)["users"].get(_key(email), {}))


def users(root: Path) -> list[str]:
    return sorted(_load(root)["users"])
