# @scry.entry
# id: code.dashboard-session-cookie~77b2745d
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:dashboard", "dashboard", "topic:auth", "auth",
#        "topic:session", "session", "session-cookie", "rds",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The one codec for the reflect dashboard's session cookie `rds`.
#   sign(secret, email, expires_at) builds the value: urlsafe base64 of
#   the JSON {"e": email, "x": expiry in epoch seconds}, a dot, and the
#   hex HMAC-SHA256 of the base64 text under the secret in
#   agent/secrets/reflect-dashboard.session_secret. read(secret, value)
#   returns the email of a value whose signature matches and whose expiry
#   is in the future, else None. read_secret(secrets_dir) reads the hex
#   secret. agent/dashboard/app.py (login, every request, WebSockets) and
#   agent/dashboard/check_login.py (the check login) both use it, so the
#   format is written once. Also: rds cookie format, signed session
#   cookie, HMAC session, session expiry, session secret, cookie codec.
# rationale: >
#   The format was written three times in app.py. The check login is a
#   fourth user of it and runs outside the dashboard process; a second
#   copy there could drift from what the dashboard accepts.
# applies: >
#   changing the dashboard session cookie, reading or signing an rds
#   cookie, debugging a refused session, adding a session lifetime
# seeded_questions:
#   - "What is the format of the dashboard rds session cookie?"
#   - "Where is the dashboard session cookie signed and checked?"
#   - "rds cookie HMAC payload"
# @scry.entry.end
"""Sign and read the dashboard's session cookie.

The value is ``<b64>.<sig>``: ``b64`` is the urlsafe base64 (no padding)
of ``{"e": <email>, "x": <expiry, epoch seconds>}`` and ``sig`` is the
hex HMAC-SHA256 of ``b64`` under the session secret.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets as _secrets
import time
from pathlib import Path

COOKIE_NAME = "rds"
SECRET_FILE = "reflect-dashboard.session_secret"


def read_secret(secrets_dir: Path) -> bytes:
    """The session secret, or ``b""`` when the file is absent or not hex."""
    try:
        return bytes.fromhex((Path(secrets_dir) / SECRET_FILE).read_text().strip())
    except (OSError, ValueError):
        return b""


def sign(secret: bytes, email: str, expires_at: float) -> str:
    """The cookie value for ``email``, good until ``expires_at``."""
    if not secret:
        raise ValueError("no session secret")
    payload = json.dumps({"e": email, "x": int(expires_at)}).encode()
    b64 = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    sig = hmac.new(secret, b64.encode(), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def read_payload(secret: bytes, value: str,
                 now: float | None = None) -> tuple[str, float] | None:
    """``(email, expires_at)`` of a cookie value, or None.

    None when there is no secret, the signature does not match, the
    payload does not parse, it names no email, or the expiry has passed.
    """
    if not secret or not value:
        return None
    try:
        b64, sig = value.rsplit(".", 1)
        expected = hmac.new(secret, b64.encode(), hashlib.sha256).hexdigest()
        # compare_digest raises on a non-ASCII str; a cookie can hold one.
        if not _secrets.compare_digest(sig.encode(), expected.encode()):
            return None
        pad = "=" * (-len(b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(b64 + pad))
        expires_at = float(payload.get("x", 0))
        email = str(payload.get("e", ""))
    except Exception:  # noqa: BLE001
        return None
    if not email or expires_at < (time.time() if now is None else now):
        return None
    return email, expires_at


def read(secret: bytes, value: str, now: float | None = None) -> str | None:
    """The email a cookie value carries, or None (see read_payload)."""
    got = read_payload(secret, value, now)
    return got[0] if got else None
