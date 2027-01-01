# @scry.entry
# id: code.dashboard-login-store~7df683fc
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:dashboard", "dashboard", "topic:auth", "auth",
#        "topic:security", "security", "login-code", "otp", "rate-limit",
#        "state-db", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The dashboard login's codes and counters, kept in agent/runtime/state.db
#   (WAL) so a dashboard restart clears neither. Table login_code holds
#   each outstanding code as an HMAC of the code (never the code), its
#   address, expiry and wrong tries; table login_limit holds counters by
#   kind (email-hour, ip-hour), identity and bucket. Expired rows are
#   pruned. Also: OTP store, login rate limit, persistent login limits,
#   restart resets guesses, code_hash, login_code, login_limit, request
#   b187c43d, answer pe.
# rationale: >
#   Each of the 56 to 122 dashboard restarts a day wiped the in-memory
#   codes and counters, giving an attacker another 25 guesses and a tell
#   that a restart happened (opinion 697ee50b, unit 2).
# applies: changing dashboard login, changing login rate limits, adding a
#   login counter, reading state.db login tables
# seeded_questions:
#   - "Where does the dashboard keep login codes?"
#   - "Do login rate limits survive a dashboard restart?"
#   - "login_code login_limit state.db schema"
# @scry.entry.end
"""Dashboard login codes and counters in state.db.

Every call opens its own connection, so the store works from any thread
and across processes; a code check runs inside ``BEGIN IMMEDIATE`` so two
tries at once cannot both count as the same attempt.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Callable

_DDL = (
    "CREATE TABLE IF NOT EXISTS login_code ("
    " otp_id TEXT PRIMARY KEY, email TEXT NOT NULL, code_hash TEXT NOT NULL,"
    " exp REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0)",
    "CREATE TABLE IF NOT EXISTS login_limit ("
    " kind TEXT NOT NULL, identity TEXT NOT NULL, bucket INTEGER NOT NULL,"
    " count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (kind, identity, bucket))",
)

HOUR = 3600
DAY = 86400
# How long each counter kind keeps its rows: the window it counts in.
_WINDOW = {"email-hour": HOUR, "ip-hour": HOUR, "email-wrong-day": DAY}

MAX_ATTEMPTS = 5


def _bucket(kind: str, now: float) -> int:
    return int(now) // _WINDOW.get(kind, HOUR)


class LoginStore:
    """Codes and counters for the dashboard login, in one SQLite file."""

    def __init__(self, db_path: Callable[[], Path] | Path,
                 key: Callable[[], bytes] | bytes = b"") -> None:
        self._path = db_path if callable(db_path) else (lambda: db_path)
        self._key = key if callable(key) else (lambda: key)
        self._lock = threading.Lock()
        self._ready: set[str] = set()

    # ── plumbing ────────────────────────────────────────────────────────

    def _conn(self) -> sqlite3.Connection:
        p = Path(self._path())
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(p), timeout=10, isolation_level=None)
        if str(p) not in self._ready:
            conn.execute("PRAGMA journal_mode=WAL")
            for stmt in _DDL:
                conn.execute(stmt)
            self._ready.add(str(p))
        return conn

    def code_hash(self, otp_id: str, code: str) -> str:
        """HMAC of the code, bound to its otp_id; the code itself is never stored."""
        k = self._key() or b""
        return hmac.new(k, f"{otp_id}:{code}".encode(), hashlib.sha256).hexdigest()

    # ── codes ───────────────────────────────────────────────────────────

    def issue(self, email: str, code: str, ttl: float = 15 * 60,
              now: float | None = None) -> str:
        """Store a new code for ``email``; return its otp_id."""
        now = time.time() if now is None else now
        otp_id = secrets.token_urlsafe(24)
        self.put(otp_id, email, code, now + ttl)
        self.prune(now)
        return otp_id

    def put(self, otp_id: str, email: str, code: str, exp: float,
            attempts: int = 0) -> None:
        with self._lock:
            conn = self._conn()
            try:
                conn.execute(
                    "INSERT OR REPLACE INTO login_code"
                    " (otp_id, email, code_hash, exp, attempts) VALUES (?,?,?,?,?)",
                    (otp_id, email, self.code_hash(otp_id, code), exp, attempts))
            finally:
                conn.close()

    def outstanding(self, email: str | None = None) -> int:
        """How many codes are stored (for ``email``, or for everyone)."""
        conn = self._conn()
        try:
            if email is None:
                row = conn.execute("SELECT COUNT(*) FROM login_code").fetchone()
            else:
                row = conn.execute("SELECT COUNT(*) FROM login_code WHERE email = ?",
                                   (email,)).fetchone()
            return int(row[0])
        finally:
            conn.close()

    def verify(self, otp_id: str, code: str, now: float | None = None,
               block: tuple[str, int] | None = None) -> tuple[str, str, int]:
        """Check ``code`` against ``otp_id``.

        Returns ``(outcome, email, remaining)``. outcome is ``ok`` (the
        code is consumed), ``invalid`` (unknown or expired), ``locked``
        (too many wrong tries; the code is removed) or ``wrong``
        (``remaining`` tries left). ``email`` is the code's address
        whenever the code was known.

        ``block=(kind, limit)``: when the code's address has reached
        ``limit`` on counter ``kind`` in this window, the code is removed
        without being compared and the outcome is ``blocked``.
        """
        now = time.time() if now is None else now
        with self._lock:
            conn = self._conn()
            try:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT email, code_hash, exp, attempts FROM login_code"
                    " WHERE otp_id = ?", (otp_id,)).fetchone()
                if row is None or row[2] < now:
                    conn.execute("COMMIT")
                    return "invalid", (row[0] if row else ""), 0
                email, stored, _exp, attempts = row
                if block is not None:
                    kind, limit = block
                    hit = conn.execute(
                        "SELECT count FROM login_limit WHERE kind=? AND identity=?"
                        " AND bucket=?", (kind, email, _bucket(kind, now))).fetchone()
                    if hit and int(hit[0]) >= limit:
                        conn.execute("DELETE FROM login_code WHERE otp_id = ?", (otp_id,))
                        conn.execute("COMMIT")
                        return "blocked", email, 0
                if attempts >= MAX_ATTEMPTS:
                    conn.execute("DELETE FROM login_code WHERE otp_id = ?", (otp_id,))
                    conn.execute("COMMIT")
                    return "locked", email, 0
                if not hmac.compare_digest(stored, self.code_hash(otp_id, code)):
                    conn.execute("UPDATE login_code SET attempts = attempts + 1"
                                 " WHERE otp_id = ?", (otp_id,))
                    conn.execute("COMMIT")
                    return "wrong", email, MAX_ATTEMPTS - attempts - 1
                conn.execute("DELETE FROM login_code WHERE otp_id = ?", (otp_id,))
                conn.execute("COMMIT")
                return "ok", email, 0
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
            finally:
                conn.close()

    # ── counters ────────────────────────────────────────────────────────

    def count(self, kind: str, identity: str, now: float | None = None) -> int:
        now = time.time() if now is None else now
        conn = self._conn()
        try:
            row = conn.execute(
                "SELECT count FROM login_limit WHERE kind=? AND identity=? AND bucket=?",
                (kind, identity, _bucket(kind, now))).fetchone()
            return int(row[0]) if row else 0
        finally:
            conn.close()

    def under(self, kind: str, identity: str, limit: int,
              now: float | None = None) -> bool:
        return self.count(kind, identity, now) < limit

    def inc(self, kind: str, identity: str, now: float | None = None) -> int:
        """Add one to the counter; return its new value."""
        now = time.time() if now is None else now
        with self._lock:
            conn = self._conn()
            try:
                b = _bucket(kind, now)
                conn.execute(
                    "INSERT INTO login_limit (kind, identity, bucket, count)"
                    " VALUES (?,?,?,1) ON CONFLICT(kind, identity, bucket)"
                    " DO UPDATE SET count = count + 1", (kind, identity, b))
                row = conn.execute(
                    "SELECT count FROM login_limit WHERE kind=? AND identity=? AND bucket=?",
                    (kind, identity, b)).fetchone()
                return int(row[0])
            finally:
                conn.close()

    # ── pruning ─────────────────────────────────────────────────────────

    def prune(self, now: float | None = None) -> None:
        """Drop expired codes and counters older than the window before this one."""
        now = time.time() if now is None else now
        with self._lock:
            conn = self._conn()
            try:
                conn.execute("DELETE FROM login_code WHERE exp < ?", (now,))
                for kind, window in _WINDOW.items():
                    conn.execute("DELETE FROM login_limit WHERE kind = ? AND bucket < ?",
                                 (kind, int(now) // window - 1))
            finally:
                conn.close()
