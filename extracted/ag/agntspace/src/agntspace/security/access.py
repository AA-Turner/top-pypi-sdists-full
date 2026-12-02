"""Remote access — node-issued credentials for callers beyond loopback
(remote-access program half 1, 2026-09-07; design note
``tasks/plan-remote-access.md``).

Until now a caller that reached the API was trusted because the API listens
on loopback (threat-model §9.8). This module is the credential a caller
presents when it is NOT on loopback:

* an **access token** — ``agnt_node_<id><secret>``, minted where the node
  runs, stored hashed in ``access_tokens`` (the MCP token store, generalised:
  ``mcp/tokens.py``), sent as ``Authorization: Bearer`` by the CLI and other
  programs;
* a **session** — opened by presenting a token once (``POST
  /api/access/login``), a second random secret stored hashed in
  ``access_sessions`` and carried by the browser as an HttpOnly cookie, so
  the SPA needs no change at any of its call sites.

:class:`AccessService` is the ONE decision: ``required(peer)`` (loopback
passes unless ``trust_proxy``), ``authenticate(...)`` (bearer, then cookie),
``scope_allows(...)`` (``read_only`` = safe methods, no WebSocket), and the
login / logout / revoke transitions. The ASGI gate (``api/access_gate.py``)
and the routes both call it — never a second copy of the rule.

Sessions expire after ``session_idle_days`` without use and
``session_max_days`` regardless; revoking a token ends every session it
opened. Refusals are rate-limited per peer (a wrong token is a guess) and
reported once per peer per window as a high-importance security event —
4xx responses are invisible to the activity middleware, so the service
logs its own. Strategy in ``_meta/remote-access/config/access.yaml``.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

from agntspace.infra.bind import is_loopback_host
from agntspace.mcp.tokens import TokenStore

log = logging.getLogger(__name__)

__all__ = [
    "ACCESS_TOKENS_TABLE", "ACCESS_TOKEN_PREFIX", "SESSION_COOKIE", "LOGIN_RATE_SCOPE", "REFUSAL_EVENT_SCOPE",
    "AccessService", "Principal", "SessionStore", "init_sessions_schema", "load_access_config",
]

ACCESS_TOKENS_TABLE = "access_tokens"
ACCESS_TOKEN_PREFIX = "agnt_node_"
SESSION_COOKIE = "agnt_session"
_SESSION_PREFIX = "agnt_sess_"
_ID_LEN = 16
_SECRET_LEN = 32
LOGIN_RATE_SCOPE = "access_login"
REFUSAL_EVENT_SCOPE = "access_refusal_event"
MACHINE_SCOPE = "machine"
# A machine token (Machines, 2026-11-13) reaches this prefix and nothing else:
# the agent channel a joined machine polls. Never the vault, never the UI API.
MACHINE_PATH_PREFIX = "/api/machine-agent/"
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})  # arch:deterministic — RFC 9110 §9.2.1's safe methods; the read_only scope is a verb allowlist, not a content judgment

_DEFAULTS: dict[str, Any] = {  # arch:deterministic — engine fallbacks for a missing YAML; access.yaml is the strategy
    "session_idle_days": 30,
    "session_max_days": 90,
    "login_attempts_per_minute": 5,
    "cookie_name": SESSION_COOKIE,
    "pairing_code_minutes": 10,
    "pairing_code_length": 8,
}


def load_access_config(raw: dict | None) -> dict[str, Any]:
    cfg = dict(_DEFAULTS)
    for key, value in dict(raw or {}).get("session", {}).items() if isinstance((raw or {}).get("session"), dict) else []:
        if key == "idle_days":
            cfg["session_idle_days"] = max(1, int(value))
        elif key == "max_days":
            cfg["session_max_days"] = max(1, int(value))
        elif key == "cookie_name" and str(value).strip():
            cfg["cookie_name"] = str(value).strip()
    login = dict((raw or {}).get("login") or {})
    if "attempts_per_minute" in login:
        cfg["login_attempts_per_minute"] = max(1, int(login["attempts_per_minute"]))
    pairing = dict((raw or {}).get("pairing") or {})
    if "code_minutes" in pairing:
        cfg["pairing_code_minutes"] = max(1, int(pairing["code_minutes"]))
    if "code_length" in pairing:
        cfg["pairing_code_length"] = max(6, min(12, int(pairing["code_length"])))
    return cfg


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def _parse_session(raw: str) -> tuple[str, str] | None:
    if not isinstance(raw, str) or not raw.startswith(_SESSION_PREFIX):
        return None
    body = raw[len(_SESSION_PREFIX):]
    if len(body) != _ID_LEN + _SECRET_LEN or not all(c in "0123456789abcdef" for c in body):
        return None
    return body[:_ID_LEN], body[_ID_LEN:]


def _now() -> datetime:
    return datetime.now(UTC)


async def init_sessions_schema(db: aiosqlite.Connection) -> None:
    await db.execute(
        """
        CREATE TABLE IF NOT EXISTS access_sessions (
            id TEXT PRIMARY KEY,
            secret_hash TEXT NOT NULL,
            token_id TEXT NOT NULL,
            scope TEXT NOT NULL DEFAULT 'full',
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            last_seen_at TEXT NOT NULL,
            user_agent TEXT NOT NULL DEFAULT '',
            revoked INTEGER NOT NULL DEFAULT 0
        )
        """,
    )
    await db.commit()


@dataclass(frozen=True, slots=True)
class Principal:
    """Who is calling, as far as the gate can tell."""

    via: str  # loopback | token | session
    scope: str = "full"
    token_id: str = ""
    session_id: str = ""
    expires_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"via": self.via, "scope": self.scope, "token_id": self.token_id, "session_id": self.session_id, "expires_at": self.expires_at}


def machine_path_allowed(path: str, *, websocket: bool = False) -> bool:
    """A machine token's ONE allowance: plain HTTP to the agent channel.

    The path must already be canonical — a ``..``, ``.`` or empty segment is
    refused outright rather than normalised, so no spelling of another route
    can start with the prefix and still reach it."""
    if websocket or not path.startswith(MACHINE_PATH_PREFIX):
        return False
    segments = path[len(MACHINE_PATH_PREFIX):].split("/")
    return all(seg not in ("", ".", "..") for seg in segments)


class SessionStore:
    """``access_sessions`` — the browser's credential, hashed."""

    def __init__(self, db: aiosqlite.Connection, *, idle_days: int = 30, max_days: int = 90) -> None:
        self._db = db
        self.idle = timedelta(days=max(1, int(idle_days)))
        self.max = timedelta(days=max(1, int(max_days)))

    async def create(self, token_id: str, scope: str, *, user_agent: str = "") -> tuple[str, dict[str, Any]]:
        sid = secrets.token_hex(_ID_LEN // 2)
        secret = secrets.token_hex(_SECRET_LEN // 2)
        now = _now()
        row = {
            "id": sid, "token_id": token_id, "scope": scope, "created_at": now.isoformat(),
            "expires_at": (now + self.max).isoformat(), "last_seen_at": now.isoformat(), "user_agent": (user_agent or "")[:200],
        }
        await self._db.execute(
            "INSERT INTO access_sessions (id, secret_hash, token_id, scope, created_at, expires_at, last_seen_at, user_agent) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (sid, _hash(secret), token_id, scope, row["created_at"], row["expires_at"], row["last_seen_at"], row["user_agent"]),
        )
        await self._db.commit()
        return f"{_SESSION_PREFIX}{sid}{secret}", row

    async def verify(self, raw: str) -> dict[str, Any] | None:
        parsed = _parse_session(raw)
        if parsed is None:
            return None
        sid, secret = parsed
        cursor = await self._db.execute(
            "SELECT secret_hash, token_id, scope, expires_at, last_seen_at, revoked FROM access_sessions WHERE id = ?", (sid,),
        )
        row = await cursor.fetchone()
        if row is None or row[5]:
            return None
        if not hmac.compare_digest(str(row[0]), _hash(secret)):
            return None
        now = _now()
        try:
            hard = datetime.fromisoformat(str(row[3]))
            seen = datetime.fromisoformat(str(row[4]))
        except ValueError:
            return None
        if now >= hard or now - seen >= self.idle:
            return None
        try:
            await self._db.execute("UPDATE access_sessions SET last_seen_at = ? WHERE id = ?", (now.isoformat(), sid))
            await self._db.commit()
        except Exception:  # noqa: BLE001
            log.debug("session last_seen touch failed", exc_info=True)
        return {"id": sid, "token_id": str(row[1]), "scope": str(row[2]), "expires_at": str(row[3])}

    async def revoke(self, session_id: str) -> bool:
        cursor = await self._db.execute("UPDATE access_sessions SET revoked = 1 WHERE id = ? AND revoked = 0", (session_id,))
        await self._db.commit()
        return (cursor.rowcount or 0) > 0

    async def revoke_for_token(self, token_id: str) -> int:
        cursor = await self._db.execute("UPDATE access_sessions SET revoked = 1 WHERE token_id = ? AND revoked = 0", (token_id,))
        await self._db.commit()
        return int(cursor.rowcount or 0)

    async def list(self) -> list[dict[str, Any]]:
        """Live sessions only — no secrets, ever."""
        now = _now()
        cursor = await self._db.execute(
            "SELECT id, token_id, scope, created_at, expires_at, last_seen_at, user_agent FROM access_sessions WHERE revoked = 0 ORDER BY last_seen_at DESC",
        )
        out: list[dict[str, Any]] = []
        for row in await cursor.fetchall():
            try:
                hard = datetime.fromisoformat(str(row[4]))
                seen = datetime.fromisoformat(str(row[5]))
            except ValueError:
                continue
            if now >= hard or now - seen >= self.idle:
                continue
            out.append({"id": row[0], "token_id": row[1], "scope": row[2], "created_at": row[3], "expires_at": row[4], "last_seen_at": row[5], "user_agent": row[6]})
        return out

    async def purge_expired(self) -> int:
        cutoff_idle = (_now() - self.idle).isoformat()
        now = _now().isoformat()
        cursor = await self._db.execute("DELETE FROM access_sessions WHERE revoked = 1 OR expires_at <= ? OR last_seen_at <= ?", (now, cutoff_idle))
        await self._db.commit()
        return int(cursor.rowcount or 0)


class AccessService:
    """The one rule, shared by the gate and the routes."""

    def __init__(
        self,
        tokens: TokenStore,
        sessions: SessionStore,
        *,
        trust_proxy: bool = False,
        config: dict | None = None,
        activity: Any = None,
        limiter: Any = None,
        tls_required: bool = False,
        https_url: str = "",
        pairings: Any = None,
    ) -> None:
        # N1 (2026-09-08): the device-pairing store; None = pairing unavailable.
        self.pairings = pairings
        self.tokens = tokens
        self.sessions = sessions
        self.trust_proxy = bool(trust_proxy)
        # Half 2 (D8.3): once this node serves TLS itself, a remote credential
        # over plain HTTP is refused. Loopback is never affected.
        self.tls_required = bool(tls_required)
        self.https_url = str(https_url or "")
        self.config = load_access_config(config) if config is None or "session_idle_days" not in config else dict(config)
        self._activity = activity
        self._limiter = limiter

    @property
    def cookie_name(self) -> str:
        return str(self.config.get("cookie_name") or SESSION_COOKIE)

    # ── the rule ────────────────────────────────────────────────────
    def set_tls(self, required: bool, https_url: str) -> None:
        """A certificate re-issue at runtime (``PUT /api/access/tls``) updates the
        live rule; the next boot reads the same answer from config."""
        self.tls_required = bool(required)
        self.https_url = str(https_url or "")

    def tls_refused(self, peer: str, scheme: str) -> bool:
        """D8.3: a non-loopback peer on a plain scheme, while this node serves
        TLS itself. Checked BEFORE any credential is read, so a token sent in
        the clear is never even looked at (and never stamps last_used)."""
        if not self.tls_required or not self.required(peer):
            return False
        return str(scheme or "").lower() not in ("https", "wss")

    # ── pairing (N1) ────────────────────────────────────────────────
    async def create_pairing(self, *, scope: str = "full", label: str = "", created_by: str = "") -> tuple[dict[str, Any], str]:
        if self.pairings is None:
            raise RuntimeError("pairing unavailable")
        return await self.pairings.create(scope=scope, label=label, minutes=int(self.config.get("pairing_code_minutes", 10)), created_by=created_by)

    async def pair(self, raw_code: str, *, device_label: str, device_kind: str, user_agent: str = "") -> dict[str, Any] | None:
        """Redeem a code: mint a token NAMED after the device at the pairing's
        scope; a browser also gets a session. ``None`` = one uniform refusal."""
        if self.pairings is None:
            return None
        claimed = await self.pairings.redeem(raw_code, device_label=device_label, device_kind=device_kind)
        if claimed is None:
            return None
        from datetime import UTC, datetime

        label = (device_label or "device").strip()[:60]
        minted = await self.tokens.create(name=f"{label} · paired {datetime.now(UTC).date().isoformat()}", scope=claimed["scope"])
        await self.pairings.attach_token(claimed["id"], minted.token_id)
        out: dict[str, Any] = {"pairing_id": claimed["id"], "token_id": minted.token_id, "scope": claimed["scope"], "device_label": label, "device_kind": device_kind}
        if device_kind == "browser":
            raw_session, row = await self.sessions.create(minted.token_id, claimed["scope"], user_agent=user_agent)
            out["raw_session"] = raw_session
            out["session_id"] = row["id"]
        else:
            out["raw_token"] = minted.raw_token
        return out

    def plain_http_detail(self) -> str:
        """The ONE wording of the D8.3 refusal, for the gate and the login route."""
        where = self.https_url or "its https:// address"
        return (
            "This AgntSpace serves HTTPS itself, so a credential is not accepted over plain HTTP from another machine. "
            f"Use {where} — the certificate authority to trust first is at {where}/api/access/ca.crt."
        )

    def required(self, peer: str) -> bool:
        """A loopback peer needs no credential — unless a reverse proxy sits
        in front (then every peer reads as loopback and the exemption would
        be a hole), which ``[server] trust_proxy`` declares."""
        if self.trust_proxy or not peer:
            return True  # an unknown address is not a loopback address
        return not is_loopback_host(peer)

    @staticmethod
    def bearer_from(headers: Mapping[str, str]) -> str:
        auth = headers.get("authorization", "")
        parts = auth.split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
        return ""

    def cookie_from(self, headers: Mapping[str, str]) -> str:
        raw = headers.get("cookie", "")
        name = self.cookie_name
        for part in raw.split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v.strip()
        return ""

    async def authenticate(self, *, peer: str, headers: Mapping[str, str]) -> Principal | None:
        if not self.required(peer):
            return Principal(via="loopback")
        bearer = self.bearer_from(headers)
        if bearer:
            verified = await self.tokens.verify(bearer)
            return Principal(via="token", scope=verified.scope, token_id=verified.token_id) if verified else None
        cookie = self.cookie_from(headers)
        if cookie:
            session = await self.sessions.verify(cookie)
            if session is None:
                return None
            return Principal(via="session", scope=str(session["scope"]), token_id=str(session["token_id"]), session_id=str(session["id"]), expires_at=str(session["expires_at"]))
        return None

    @staticmethod
    def scope_allows(principal: Principal, *, method: str, websocket: bool, path: str = "") -> bool:
        if principal.scope == MACHINE_SCOPE:
            return machine_path_allowed(path, websocket=websocket)
        if principal.scope != "read_only":
            return True
        return (not websocket) and (method or "GET").upper() in _SAFE_METHODS

    # ── transitions ─────────────────────────────────────────────────
    async def login_allowed(self, peer: str) -> bool:
        if self._limiter is None:
            return True
        try:
            return bool(await self._limiter.acquire(LOGIN_RATE_SCOPE, caller=peer or "unknown"))
        except Exception:  # noqa: BLE001
            log.debug("login rate limiter unavailable; allowing", exc_info=True)
            return True

    async def login(self, raw_token: str, *, user_agent: str = "") -> tuple[str, dict[str, Any]] | None:
        verified = await self.tokens.verify(raw_token or "")
        if verified is None:
            return None
        return await self.sessions.create(verified.token_id, verified.scope, user_agent=user_agent)

    async def logout(self, raw_session: str) -> bool:
        parsed = _parse_session(raw_session or "")
        if parsed is None:
            return False
        return await self.sessions.revoke(parsed[0])

    async def revoke_token(self, token_id: str) -> dict[str, Any]:
        revoked = await self.tokens.revoke(token_id)
        closed = await self.sessions.revoke_for_token(token_id)
        return {"revoked": revoked, "sessions_closed": closed}

    async def note_refusal(self, peer: str, reason: str, *, path: str = "") -> None:
        """One high-importance event per peer per window — 4xx responses never
        reach the activity middleware, so the refusal has to say so itself."""
        if self._activity is None:
            return
        allowed = True
        if self._limiter is not None:
            try:
                allowed = bool(await self._limiter.acquire(REFUSAL_EVENT_SCOPE, caller=peer or "unknown"))
            except Exception:  # noqa: BLE001
                allowed = True
        if not allowed:
            return
        try:
            self._activity.log(
                "security", "remote_auth_refused",
                f"A caller at {peer or 'unknown'} was refused ({reason}) — remote access needs a token minted on this machine",
                {"peer": peer, "reason": reason, "path": path}, importance="high",
            )
        except Exception:  # noqa: BLE001
            log.debug("remote_auth_refused event failed", exc_info=True)
