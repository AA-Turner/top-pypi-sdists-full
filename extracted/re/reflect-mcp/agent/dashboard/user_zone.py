# @scry.entry
# id: code.user-zone~d51fc410
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:time-zone"
#   - "time-zone"
#   - "topic:voice"
#   - "voice"
#   - "scope:dashboard"
#   - "dashboard"
#   - "topic:cookie"
#   - "cookie"
# summary: >
#   The user's time zone for the dashboard server. The browser writes its
#   IANA zone (Intl.DateTimeFormat().resolvedOptions().timeZone) to the
#   cookie rtz on every page load; the server reads the cookie on each
#   request and saves the last zone it saw for each user in
#   agent/runtime/state/user-zones.json, for work that runs without a
#   browser (a voice tool called by the provider). With no cookie and no
#   saved zone the zone is UTC and the source says so. Also: rtz cookie,
#   user-zones.json, IANA time zone, America/Phoenix, zoneinfo, resolve,
#   zone_for_user, local_iso, spoken times in the user's zone, UTC
#   fallback, originator request e2bc58f5.
# rationale: >
#   The Overseer speaks times and works out "overnight" for the user on
#   the call. Without a per-user zone it would use the server's clock,
#   which is UTC.
# applies: reading the user's time zone on the server, changing the rtz cookie, adding a feature that speaks or shows a time for a user, debugging a time the Overseer said in UTC
# seeded_questions:
#   - "How does the server know the user's time zone?"
#   - "What is the rtz cookie?"
#   - "Where is the last time zone of each user saved?"
#   - "user time zone cookie saved zone UTC fallback"
# @scry.entry.end
"""The user's time zone: a cookie the browser writes, and the last zone
the server saw for each user."""

from __future__ import annotations

import datetime
import json
import re
import threading
from pathlib import Path
from urllib.parse import unquote
from zoneinfo import ZoneInfo

COOKIE = "rtz"
STATE_FILE = "user-zones.json"
UTC = "UTC"
# Said by the Overseer when no zone is known for the user.
UTC_NOTE = ("No time zone is known for this user, so times are in UTC. "
            "Opening any dashboard page in a browser records the zone.")

# What a page runs on every load: the browser's zone into the cookie,
# for a year. The React app runs the same statement in main.tsx.
COOKIE_JS = (
    "try{document.cookie='" + COOKIE + "='+encodeURIComponent("
    "Intl.DateTimeFormat().resolvedOptions().timeZone)"
    "+';path=/;max-age=31536000;samesite=lax'}catch(e){}"
)
SCRIPT_TAG = f"<script>{COOKIE_JS}</script>"

_NAME_RE = re.compile(r"^[A-Za-z0-9_+\-]+(/[A-Za-z0-9_+\-]+){0,3}$")
_lock = threading.Lock()
# (file, user) -> the zone last saved by this process, so a request
# whose cookie has not changed reads no file.
_seen: dict[tuple[str, str], str] = {}


def state_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / STATE_FILE


def valid(name) -> str:
    """The IANA zone name when name is one this server knows, else ''.
    The value comes from a cookie, so it is checked before any use."""
    s = unquote(str(name or "")).strip()
    if not s or len(s) > 64 or not _NAME_RE.match(s):
        return ""
    try:
        ZoneInfo(s)
    except Exception:  # noqa: BLE001 - unknown key, bad path, no tzdata
        return ""
    return s


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def saved(path: Path, email: str) -> str:
    """The last zone the server saw for this user, or ''."""
    entry = _load(path).get(email or "")
    return valid(entry.get("zone")) if isinstance(entry, dict) else ""


def save(path: Path, email: str, zone: str, now: float | None = None) -> bool:
    """Save zone as this user's last seen zone. Writes only when the
    zone changed, so a page load costs one small read. True if written."""
    zone = valid(zone)
    if not email or not zone:
        return False
    key = (str(path), email)
    if _seen.get(key) == zone and path.exists():
        return False
    with _lock:
        data = _load(path)
        entry = data.get(email)
        _seen[key] = zone
        if isinstance(entry, dict) and entry.get("zone") == zone:
            return False
        at = datetime.datetime.fromtimestamp(
            now if now is not None else datetime.datetime.now().timestamp(),
            datetime.timezone.utc)
        data[email] = {"zone": zone,
                       "seen_at": at.strftime("%Y-%m-%dT%H:%M:%SZ")}
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=1, sort_keys=True))
        tmp.replace(path)
    return True


def resolve(cookie_value, path: Path, email: str) -> tuple[str, str]:
    """(zone, source) for one request: the cookie when it names a zone
    ("cookie", and the zone is saved for the user), else the user's saved
    zone ("saved"), else UTC ("utc")."""
    zone = valid(cookie_value)
    if zone:
        save(path, email, zone)
        return zone, "cookie"
    return zone_for_user(path, email)


def zone_for_user(path: Path, email: str) -> tuple[str, str]:
    """(zone, source) with no browser on the request: the saved zone
    ("saved") or UTC ("utc")."""
    zone = saved(path, email)
    return (zone, "saved") if zone else (UTC, "utc")


def local(ts: float, zone: str) -> datetime.datetime:
    return datetime.datetime.fromtimestamp(ts, ZoneInfo(valid(zone) or UTC))


def local_iso(ts: float, zone: str) -> str:
    """ts in the zone, to the minute, with its offset:
    2026-12-17T17:05-07:00."""
    return local(ts, zone).isoformat(timespec="minutes")
