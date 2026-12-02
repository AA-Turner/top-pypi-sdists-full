"""MCP bearer token store — authentication for remote MCP clients.

The SSE transport (``/mcp/sse`` on the running FastAPI server) is reachable
over the network, unlike the stdio launcher which only accepts a subprocess
parent. Exposing tool execution to anyone who can reach port 8000 is
unacceptable, so every SSE request must carry an ``Authorization: Bearer <token>``
header (or ``?token=...`` query param) that resolves to a live, non-revoked
token in this store.

Tokens are stored as **sha256 hashes of the secret half**, never in plaintext.
The id half is public (used for lookup); the secret half is what the user
pastes into their MCP client config. We show the full raw token exactly once
at creation time — after that, we can only revoke, never read.

Schema lives in ``mcp_tokens`` on the per-vault SQLite DB.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import aiosqlite

log = logging.getLogger(__name__)


_RAW_PREFIX = "agnt_mcp_"  # Makes leaked tokens grep-able / identifiable.
_ID_LEN = 16  # hex chars — public, used for lookup
_SECRET_LEN = 32  # hex chars — private, only the hash lands in DB
_TOTAL_LEN = len(_RAW_PREFIX) + _ID_LEN + _SECRET_LEN


# Supported token scopes. Keep this set closed — unknown scopes fall back
# to ``full`` in ``_normalize_scope()`` with a logged warning, never crash.
# Adding a new scope is additive: update ``SCOPES``, add enforcement
# in mcp/server.py:_is_tool_allowed_for_scope(), expose in the UI.
# ``machine`` (2026-11-13) is an ACCESS token's scope only: a machine that
# joined the hub may reach ``/api/machine-agent/*`` and nothing else
# (``AccessService.scope_allows``). The MCP server never grants it more than
# read_only (``create_mcp_server`` coerces any scope it does not know).
SCOPES: frozenset[str] = frozenset({"full", "read_only", "machine"})
DEFAULT_SCOPE = "full"


def _normalize_scope(raw: str | None) -> str:
    """Coerce stored / incoming scope strings to a known value. Unknown → full."""
    if raw in SCOPES:
        return raw
    if raw:  # non-empty but unrecognized — log so it surfaces in debugging
        log.warning("Unknown token scope %r, defaulting to %r", raw, DEFAULT_SCOPE)
    return DEFAULT_SCOPE


@dataclass(slots=True, frozen=True)
class MintedToken:
    """Returned once at creation — the user must save this value themselves."""

    token_id: str
    raw_token: str  # Full "agnt_mcp_<id><secret>" — DO NOT log.
    name: str
    scope: str
    created_at: str


@dataclass(slots=True, frozen=True)
class VerifiedToken:
    """Returned by ``TokenStore.verify`` on success — scope travels with identity.

    Callers use the scope to decide which tools the bearer can invoke. The
    enforcement layer is in ``mcp/server.py``, not here — this module only
    reports what was signed.
    """

    token_id: str
    scope: str


def _hash_secret(secret: str) -> str:
    """Constant-time-safe hash of the secret half of a token."""
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def _parse_raw_token(raw: str, prefix: str = _RAW_PREFIX) -> tuple[str, str] | None:
    """Split ``<prefix><id><secret>`` into ``(id, secret)``.

    Returns ``None`` when the input shape is wrong — callers treat that
    as an invalid token, not an error condition.
    """
    if not isinstance(raw, str) or not raw.startswith(prefix):
        return None
    body = raw[len(prefix):]
    if len(body) != _ID_LEN + _SECRET_LEN:
        return None
    # Character whitelist — reject anything non-hex (prevents SQLi vectors
    # even though we use parameterized queries; defense in depth).
    if not all(c in "0123456789abcdef" for c in body.lower()):
        return None
    return body[:_ID_LEN], body[_ID_LEN:]


def _check_table(table: str) -> str:
    # Table names cannot be bound parameters; the closed set below is the
    # only thing that ever reaches the SQL text (defence in depth).
    if table not in ("mcp_tokens", "access_tokens"):  # arch:deterministic — the two token stores that exist
        raise ValueError(f"unknown token table {table!r}")
    return table


_COLUMNS = """
            id TEXT PRIMARY KEY,
            secret_hash TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            scope TEXT NOT NULL DEFAULT 'full',
            created_at TEXT NOT NULL,
            last_used_at TEXT DEFAULT NULL,
            revoked INTEGER NOT NULL DEFAULT 0,
            revoked_at TEXT DEFAULT NULL
"""
_DDL = {
    "mcp_tokens": "CREATE TABLE IF NOT EXISTS mcp_tokens (" + _COLUMNS + ")",
    "access_tokens": "CREATE TABLE IF NOT EXISTS access_tokens (" + _COLUMNS + ")",  # remote access (2026-09-07)
}


async def init_schema(db: aiosqlite.Connection, table: str = "mcp_tokens") -> None:
    """Create the token table (``mcp_tokens`` by default; the remote-access
    program's ``access_tokens`` is the same shape). Idempotent.

    Includes an idempotent migration to add the ``scope`` column on DBs
    minted before scoped tokens existed — existing rows get ``full`` so
    the prior behavior is preserved exactly.
    """
    table = _check_table(table)
    # One literal statement per table: the DB table-isolation guard reads
    # source text for CREATE TABLE names, and a templated name is invisible.
    await db.execute(_DDL[table])
    # Migration: add scope column to tables minted before scoping shipped.
    # ALTER TABLE ADD COLUMN is idempotent via the except guard below.
    try:
        await db.execute(
            f"ALTER TABLE {table} ADD COLUMN scope TEXT NOT NULL DEFAULT 'full'",
        )
    except Exception:
        pass  # column already exists — idempotent
    await db.commit()


class TokenStore:
    """Persistent bearer-token store — MCP tokens by default; the remote-access
    program instantiates it over ``access_tokens`` with the ``agnt_node_`` prefix."""

    def __init__(self, db: aiosqlite.Connection, *, table: str = "mcp_tokens", prefix: str = _RAW_PREFIX) -> None:
        self._db = db
        self._table = _check_table(table)
        self._prefix = prefix

    async def create(self, name: str = "", scope: str = DEFAULT_SCOPE) -> MintedToken:
        """Mint a new token. The raw token is returned ONCE and never persisted.

        ``scope`` decides which tools the bearer can invoke. Unknown
        values fall back to ``full`` via ``_normalize_scope``, so the API
        layer can safely pass user input through.
        """
        scope = _normalize_scope(scope)
        token_id = secrets.token_hex(_ID_LEN // 2)
        secret = secrets.token_hex(_SECRET_LEN // 2)
        raw = f"{self._prefix}{token_id}{secret}"
        assert len(raw) == len(self._prefix) + _ID_LEN + _SECRET_LEN  # sanity
        created_at = datetime.now(UTC).isoformat()
        await self._db.execute(
            f"INSERT INTO {self._table} (id, secret_hash, name, scope, created_at) VALUES (?, ?, ?, ?, ?)",
            (token_id, _hash_secret(secret), name or "", scope, created_at),
        )
        await self._db.commit()
        return MintedToken(
            token_id=token_id,
            raw_token=raw,
            name=name or "",
            scope=scope,
            created_at=created_at,
        )

    async def list(self) -> list[dict[str, Any]]:
        """List tokens (public fields only — never exposes hashes or raw secrets)."""
        cursor = await self._db.execute(
            f"""
            SELECT id, name, scope, created_at, last_used_at, revoked, revoked_at
            FROM {self._table}
            ORDER BY created_at DESC
            """,
            # NOTE: raw string ordering, NOT SQLite's datetime() function —
            # the latter truncates to second precision and loses ordering
            # for tokens minted in quick succession. Our ISO-8601 UTC
            # timestamps (with microseconds + fixed +00:00 suffix) sort
            # correctly lexicographically.
        )
        rows = await cursor.fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "scope": _normalize_scope(row["scope"]),
                "created_at": row["created_at"],
                "last_used_at": row["last_used_at"],
                "revoked": bool(row["revoked"]),
                "revoked_at": row["revoked_at"],
                # Convenience field for UIs — the visible prefix is enough
                # to recognize which token is which without leaking secrets.
                "prefix": f"{self._prefix}{row['id']}\u2026",
            }
            for row in rows
        ]

    async def get(self, token_id: str) -> dict[str, Any] | None:
        """One token's public fields by id (never the hash) — what a session
        needs to say WHICH device it is (N3: the node badge)."""
        cursor = await self._db.execute(
            f"SELECT id, name, scope, created_at, last_used_at, revoked, revoked_at FROM {self._table} WHERE id = ?",
            (token_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return {
            "id": row["id"], "name": row["name"], "scope": _normalize_scope(row["scope"]),
            "created_at": row["created_at"], "last_used_at": row["last_used_at"],
            "revoked": bool(row["revoked"]), "revoked_at": row["revoked_at"],
        }

    async def revoke(self, token_id: str) -> bool:
        """Revoke a token by id. Returns True if a live token was revoked."""
        now = datetime.now(UTC).isoformat()
        cursor = await self._db.execute(
            f"""
            UPDATE {self._table}
            SET revoked = 1, revoked_at = ?
            WHERE id = ? AND revoked = 0
            """,
            (now, token_id),
        )
        await self._db.commit()
        return cursor.rowcount > 0

    async def verify(self, raw_token: str) -> VerifiedToken | None:
        """Verify a raw token. Returns a ``VerifiedToken`` (id + scope) on success.

        Constant-time comparison on the hash prevents timing side channels
        from revealing which tokens exist. Also bumps ``last_used_at``
        on success (best-effort — any DB error is swallowed).

        Callers use ``.scope`` to decide tool authorization. The scope
        value is always one of ``SCOPES`` — unknown stored values coerce
        to ``DEFAULT_SCOPE`` via ``_normalize_scope``.
        """
        parsed = _parse_raw_token(raw_token, self._prefix)
        if parsed is None:
            return None
        token_id, secret = parsed
        cursor = await self._db.execute(
            f"SELECT secret_hash, scope, revoked FROM {self._table} WHERE id = ?",
            (token_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        if row["revoked"]:
            return None
        stored_hash = row["secret_hash"]
        provided_hash = _hash_secret(secret)
        if not hmac.compare_digest(stored_hash, provided_hash):
            return None
        # Best-effort touch — never raise into the auth path.
        try:
            await self._db.execute(
                f"UPDATE {self._table} SET last_used_at = ? WHERE id = ?",
                (datetime.now(UTC).isoformat(), token_id),
            )
            await self._db.commit()
        except Exception:
            log.debug("Failed to update last_used_at for token %s", token_id, exc_info=True)
        return VerifiedToken(token_id=token_id, scope=_normalize_scope(row["scope"]))

    async def any_live(self) -> bool:
        """True if at least one non-revoked token exists. Used to decide
        whether to auto-reject SSE requests (no tokens = SSE disabled)."""
        cursor = await self._db.execute(
            f"SELECT 1 FROM {self._table} WHERE revoked = 0 LIMIT 1",
        )
        row = await cursor.fetchone()
        return row is not None
