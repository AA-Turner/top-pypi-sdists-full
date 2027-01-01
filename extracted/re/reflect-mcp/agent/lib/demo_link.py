# @scry.entry
# id: code.demo-link~1510eea3
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:demo-boxes", "demo-boxes", "topic:auth", "auth", "sign-in-link",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Mints and checks the one-tap sign-in token a demo box accepts: email,
#   expiry and nonce signed with a per-box key, spent once by recording the
#   nonce in state.db. Both the originator's machine (mint) and the box
#   (parse, consume) use it. Also: demo link token, magic link, single-use
#   link, HMAC token, /login/link, demo-link secret.
# rationale: >
#   One module for both ends of the link, so the token the originator mints
#   is the token the box checks.
# applies: >
#   changing the demo sign-in link, adding a link lifetime, debugging a
#   link a box refuses
# seeded_questions:
#   - "How is a demo box sign-in token made and checked?"
#   - "demo link single use nonce"
# depends_on:
#   - "design.demo-boxes~25d5d51a"
# @scry.entry.end
"""One-tap sign-in links for demo boxes.

A demo box (``agent/lib/demo_boxes``) lets one attendee in by an emailed
link instead of a 6-digit code. The originator's machine mints the
token; the box checks it. Both sides hold one shared key, written to the
box as ``agent/secrets/demo-link.secret`` when the box is set up. A box
without that file has no link sign-in at all, so the originator's own
dashboard login is unchanged.

Token shape: ``<email>.<expires>.<nonce>.<signature>``, url-safe, where
the signature is HMAC-SHA256 over the first three parts. A token is good
once: the box records the nonce in ``agent/runtime/state.db`` when the
attendee taps the button on the page the link opens, and refuses it
after that. Opening the link only shows the button, so a mail scanner
that fetches the link does not use the token up.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import sqlite3
import time
from pathlib import Path

SECRET_FILE = "demo-link.secret"
DEFAULT_WINDOW_S = 3 * 3600  # the demo window: about 3 hours

_DDL = ("CREATE TABLE IF NOT EXISTS demo_link_used ("
        " nonce TEXT PRIMARY KEY, email TEXT NOT NULL, used_at REAL NOT NULL)")


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def new_key() -> str:
    """A fresh shared key for one box."""
    return secrets.token_hex(32)


def _sig(key: str, body: str) -> str:
    return _b64(hmac.new(key.encode(), body.encode(), hashlib.sha256).digest())


def mint(key: str, email: str, *, ttl_s: float = DEFAULT_WINDOW_S,
         now: float | None = None) -> str:
    """A token that lets ``email`` in once, for ``ttl_s`` seconds."""
    now = time.time() if now is None else now
    body = f"{_b64(email.strip().lower().encode())}.{int(now + ttl_s)}.{secrets.token_urlsafe(12)}"
    return f"{body}.{_sig(key, body)}"


def parse(key: str, token: str, now: float | None = None) -> tuple[str, str, str]:
    """Check a token's signature and expiry.

    Returns ``(outcome, email, nonce)``. outcome is ``ok``, ``expired`` or
    ``invalid`` (malformed or the signature does not match). Does not
    look at whether the token was used.
    """
    now = time.time() if now is None else now
    parts = (token or "").strip().split(".")
    if len(parts) != 4 or not key:
        return "invalid", "", ""
    body = ".".join(parts[:3])
    if not hmac.compare_digest(_sig(key, body), parts[3]):
        return "invalid", "", ""
    try:
        email = _unb64(parts[0]).decode()
        expires = int(parts[1])
    except (ValueError, UnicodeDecodeError):
        return "invalid", "", ""
    if expires < now:
        return "expired", email, parts[2]
    return "ok", email, parts[2]


def read_key(secrets_dir: Path) -> str:
    """The box's shared key, or '' when this is not a demo box."""
    try:
        return (Path(secrets_dir) / SECRET_FILE).read_text().strip()
    except OSError:
        return ""


def _conn(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10, isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(_DDL)
    return conn


def is_used(db_path: Path, nonce: str) -> bool:
    conn = _conn(db_path)
    try:
        return conn.execute("SELECT 1 FROM demo_link_used WHERE nonce = ?",
                            (nonce,)).fetchone() is not None
    finally:
        conn.close()


def consume(db_path: Path, key: str, token: str, now: float | None = None) -> tuple[str, str]:
    """Use a token up. Returns ``(outcome, email)``.

    outcome is ``ok`` (the token is now spent), ``used``, ``expired`` or
    ``invalid``. Two taps at once cannot both succeed: the nonce is the
    primary key of the used-table.
    """
    now = time.time() if now is None else now
    outcome, email, nonce = parse(key, token, now)
    if outcome != "ok":
        return outcome, email
    conn = _conn(db_path)
    try:
        try:
            conn.execute("INSERT INTO demo_link_used (nonce, email, used_at) VALUES (?,?,?)",
                         (nonce, email, now))
        except sqlite3.IntegrityError:
            return "used", email
        return "ok", email
    finally:
        conn.close()


def link_url(host: str, token: str) -> str:
    """The URL emailed to an attendee."""
    return f"https://{host}/login/link?t={token}"
