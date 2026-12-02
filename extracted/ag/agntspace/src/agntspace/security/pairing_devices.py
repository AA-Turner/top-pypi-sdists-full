"""Device pairing — a short code that admits ONE device to this node, once
(remote-node program N1, 2026-09-08; ``tasks/plan-node-pairing.md`` D1/D3).

A pairing is an intent the owner creates on the node: "the next device that
presents this code is mine." The code is eight characters from an unambiguous
base32 alphabet (no 0/O/1/I), shown as ``XXXX-XXXX``, hashed at rest,
compared constant-time, single-use, and dead after ``code_minutes``. Redeeming
it mints an access token named after the device — the same token half 1 of
remote access already understands — so revocation, sessions and scopes are
unchanged; only the way in changed.

Distinct from ``security/pairing.py`` (channel DM pairing: a sender proving
they are the owner to a bot) by purpose and by table.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import aiosqlite

__all__ = [
    "CODE_ALPHABET",
    "DevicePairingStore",
    "format_code",
    "init_device_pairings_schema",
    "normalize_code",
]

# Base32 without the four characters people confuse. arch:deterministic —
# an alphabet, not a policy; the length and the lifetime are YAML.
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

DEVICE_PAIRINGS_TABLE = "device_pairings"

# One literal statement: the DB table-isolation guard reads source text for
# CREATE TABLE names, and a templated name is invisible to it.
_DDL = """
CREATE TABLE IF NOT EXISTS device_pairings (
    id TEXT PRIMARY KEY,
    code_hash TEXT NOT NULL,
    scope TEXT NOT NULL DEFAULT 'full',
    label TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at TEXT DEFAULT NULL,
    device_label TEXT NOT NULL DEFAULT '',
    device_kind TEXT NOT NULL DEFAULT '',
    token_id TEXT DEFAULT NULL,
    cancelled_at TEXT DEFAULT NULL
)
"""


async def init_device_pairings_schema(db: aiosqlite.Connection) -> None:
    await db.execute(_DDL)
    await db.commit()


def _now() -> datetime:
    return datetime.now(UTC)


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode("ascii")).hexdigest()


def normalize_code(raw: str) -> str:
    """What a person typed → the canonical code: uppercase, separators dropped.
    Characters outside the alphabet stay (and fail the hash), never mapped —
    guessing what someone meant is how a wrong code becomes a right one."""
    return "".join(ch for ch in str(raw or "").upper() if ch not in " -_.")


def format_code(code: str) -> str:
    """``XXXXXXXX`` → ``XXXX-XXXX`` for display."""
    return "-".join(code[i : i + 4] for i in range(0, len(code), 4))


@dataclass(frozen=True)
class PairLink:
    """What a pairing link (or a bare code) carries. ``address`` is the
    node's origin (scheme + host + port; empty for a bare code), ``code``
    the normalised code, ``fingerprint_prefix`` the CA's SHA-256 prefix as
    lowercase hex without colons (empty when the link carried none)."""

    address: str
    code: str
    fingerprint_prefix: str


def parse_pair_link(text: str) -> PairLink:
    """``<address>/pair#<CODE>&fp=<hex>`` (the QR / the modal's link) or a
    bare ``XXXX-XXXX`` → its parts. A link without a scheme is read as
    https when it carries a fingerprint (a fingerprint means the node serves
    TLS) and http otherwise. Raises ``ValueError`` with a plain sentence for
    anything that is neither — the mirror of the page's ``codeFromHash``."""
    from urllib.parse import urlsplit

    raw = str(text or "").strip()
    if not raw:
        raise ValueError("Give the pairing link from the QR, or the code shown beside it.")
    if "#" not in raw and "/" not in raw and "://" not in raw:
        code = normalize_code(raw)
        if not code:
            raise ValueError("That is not a pairing code.")
        return PairLink(address="", code=code, fingerprint_prefix="")
    fragment = raw.split("#", 1)[1] if "#" in raw else ""
    head, *rest = [p for p in fragment.split("&")]
    code = normalize_code(head)
    if not code:
        raise ValueError("The link carries no pairing code (expected <address>/pair#<CODE>).")
    prefix = ""
    for part in rest:
        key, _, value = part.partition("=")
        if key.strip().lower() == "fp":
            prefix = value.replace(":", "").strip().lower()
    if prefix and any(ch not in "0123456789abcdef" for ch in prefix):
        raise ValueError("The fingerprint in the link is not hex; the link is damaged.")
    before = raw.split("#", 1)[0]
    if "://" not in before:
        before = ("https://" if prefix else "http://") + before
    parts = urlsplit(before)
    if not parts.netloc:
        raise ValueError("The link names no host (expected <address>/pair#<CODE>).")
    return PairLink(address=f"{parts.scheme}://{parts.netloc}", code=code, fingerprint_prefix=prefix)


def fingerprint_matches(full: str, expected: str) -> bool:
    """Does a certificate's ``AB:CD:…`` SHA-256 start with ``expected`` (the
    link's 16-hex prefix, or a full fingerprint typed from the node)? Colons,
    spaces and case are ignored; fewer than 8 hex chars is refused — too
    short to mean anything, and a check that passes on nothing is worse
    than no check."""
    norm_full = "".join(ch for ch in str(full or "").lower() if ch in "0123456789abcdef")
    norm_expected = "".join(ch for ch in str(expected or "").lower() if ch in "0123456789abcdef")
    if len(norm_expected) < 8 or not norm_full:
        return False
    return hmac.compare_digest(norm_full[: len(norm_expected)], norm_expected)


class DevicePairingStore:
    def __init__(self, db: aiosqlite.Connection, *, code_length: int = 8) -> None:
        self._db = db
        self._code_length = max(6, min(12, int(code_length)))

    # ── owner side ────────────────────────────────────────────────────
    async def create(self, *, scope: str = "full", label: str = "", minutes: int = 10, created_by: str = "") -> tuple[dict[str, Any], str]:
        """A new pairing; returns ``(row, raw_code)``. The raw code exists in
        this return value and nowhere else."""
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(self._code_length))
        now = _now()
        row = {
            "id": secrets.token_hex(8),
            "scope": scope if scope in ("full", "read_only", "machine") else "full",
            "label": str(label or "")[:80],
            "created_by": str(created_by or "")[:80],
            "created_at": now.isoformat(timespec="seconds"),
            "expires_at": (now + timedelta(minutes=max(1, int(minutes)))).isoformat(timespec="seconds"),
        }
        await self._db.execute(
            "INSERT INTO device_pairings (id, code_hash, scope, label, created_by, created_at, expires_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (row["id"], _hash(code), row["scope"], row["label"], row["created_by"], row["created_at"], row["expires_at"]),
        )
        await self._db.commit()
        return row, code

    async def cancel(self, pairing_id: str) -> bool:
        cur = await self._db.execute(
            "UPDATE device_pairings SET cancelled_at = ? WHERE id = ? AND used_at IS NULL AND cancelled_at IS NULL",
            (_now().isoformat(timespec="seconds"), pairing_id),
        )
        await self._db.commit()
        return cur.rowcount > 0

    async def list_active(self) -> list[dict[str, Any]]:
        """Pending pairings (never the codes): what the Settings block lists."""
        now = _now().isoformat(timespec="seconds")
        cur = await self._db.execute(
            "SELECT id, scope, label, created_by, created_at, expires_at FROM device_pairings "
            "WHERE used_at IS NULL AND cancelled_at IS NULL AND expires_at > ? ORDER BY created_at DESC",
            (now,),
        )
        rows = await cur.fetchall()
        return [dict(zip(("id", "scope", "label", "created_by", "created_at", "expires_at"), r, strict=True)) for r in rows]

    async def purge_expired(self, *, older_than_days: int = 7) -> int:
        cutoff = (_now() - timedelta(days=older_than_days)).isoformat(timespec="seconds")
        cur = await self._db.execute("DELETE FROM device_pairings WHERE expires_at < ?", (cutoff,))
        await self._db.commit()
        return cur.rowcount

    # ── device side ───────────────────────────────────────────────────
    async def redeem(self, raw_code: str, *, device_label: str, device_kind: str) -> dict[str, Any] | None:
        """Consume a code. ``None`` for wrong, expired, cancelled or used —
        the caller answers one uniform refusal. The claim is one UPDATE with
        every condition in its WHERE, so two devices presenting the same
        code at once cannot both win."""
        code = normalize_code(raw_code)
        if len(code) != self._code_length or any(ch not in CODE_ALPHABET for ch in code):
            return None
        digest = _hash(code)
        now = _now().isoformat(timespec="seconds")
        cur = await self._db.execute(
            "SELECT id, code_hash, scope, label FROM device_pairings WHERE used_at IS NULL AND cancelled_at IS NULL AND expires_at > ?",
            (now,),
        )
        candidates = await cur.fetchall()
        match = next((r for r in candidates if hmac.compare_digest(str(r[1]), digest)), None)
        if match is None:
            return None
        claim = await self._db.execute(
            "UPDATE device_pairings SET used_at = ?, device_label = ?, device_kind = ? "
            "WHERE id = ? AND used_at IS NULL AND cancelled_at IS NULL AND expires_at > ?",
            (now, str(device_label or "")[:80], str(device_kind or "")[:20], match[0], now),
        )
        await self._db.commit()
        if claim.rowcount != 1:
            return None
        return {"id": match[0], "scope": match[2], "label": match[3]}

    async def attach_token(self, pairing_id: str, token_id: str) -> None:
        await self._db.execute("UPDATE device_pairings SET token_id = ? WHERE id = ?", (token_id, pairing_id))
        await self._db.commit()
