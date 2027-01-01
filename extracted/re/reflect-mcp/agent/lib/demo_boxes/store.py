"""The demo box registry: one row per sign-up, in state.db.

State of a row, in ``status``: ``signed_up`` (no box yet), ``provisioning``,
``ready``, ``failed`` and ``destroyed``. The row keeps the box's link key
until teardown, which clears it.
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any, Callable

from . import config

COLUMNS = (
    "session", "email", "name", "box_id", "host", "droplet_id", "ip", "dns_id",
    "link_key", "status", "detail", "present", "provisioned_at", "check_at",
    "check_ok", "check_detail", "sent_at", "send_error", "destroyed_at", "created_at",
)

_DDL = (
    "CREATE TABLE IF NOT EXISTS demo_box ("
    " session TEXT NOT NULL, email TEXT NOT NULL, name TEXT NOT NULL DEFAULT '',"
    " box_id TEXT, host TEXT, droplet_id INTEGER, ip TEXT, dns_id TEXT, link_key TEXT,"
    " status TEXT NOT NULL DEFAULT 'signed_up', detail TEXT NOT NULL DEFAULT '',"
    " present INTEGER NOT NULL DEFAULT 1, provisioned_at REAL, check_at REAL,"
    " check_ok INTEGER, check_detail TEXT NOT NULL DEFAULT '', sent_at REAL,"
    " send_error TEXT NOT NULL DEFAULT '', destroyed_at REAL, created_at REAL NOT NULL,"
    " PRIMARY KEY (session, email))",
)


class Store:
    def __init__(self, path: "Callable[[], Path] | Path | None" = None) -> None:
        if path is None:
            self._path = config.state_db
        else:
            self._path = path if callable(path) else (lambda: path)

    def _conn(self) -> sqlite3.Connection:
        p = Path(self._path())
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(p), timeout=15, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        for stmt in _DDL:
            conn.execute(stmt)
        return conn

    def upsert_signups(self, session: str, people: "list[dict[str, str]]") -> int:
        """Add sign-ups that are new. Returns how many were added."""
        added = 0
        conn = self._conn()
        try:
            for p in people:
                email = p["email"].strip().lower()
                cur = conn.execute(
                    "INSERT OR IGNORE INTO demo_box (session, email, name, created_at)"
                    " VALUES (?,?,?,?)", (session, email, p.get("name", ""), time.time()))
                added += cur.rowcount
                if cur.rowcount == 0 and p.get("name"):
                    conn.execute("UPDATE demo_box SET name=? WHERE session=? AND email=?",
                                 (p["name"], session, email))
        finally:
            conn.close()
        return added

    def drop_unprovisioned(self, session: str, emails: "set[str]") -> int:
        """Remove rows with no box yet for ``emails`` (people who did not tick the
        workshop box but were listed by an earlier sync). Rows with a box stay."""
        conn = self._conn()
        n = 0
        try:
            for e in emails:
                n += conn.execute(
                    "DELETE FROM demo_box WHERE session=? AND email=? AND status='signed_up'"
                    " AND box_id IS NULL", (session, e.strip().lower())).rowcount
        finally:
            conn.close()
        return n

    def rows(self, session: str, *, live_only: bool = False) -> "list[dict[str, Any]]":
        conn = self._conn()
        try:
            sql = "SELECT * FROM demo_box WHERE session=?"
            if live_only:
                sql += " AND status != 'destroyed'"
            return [dict(r) for r in conn.execute(sql + " ORDER BY created_at, email", (session,))]
        finally:
            conn.close()

    def get(self, session: str, email: str) -> "dict[str, Any] | None":
        conn = self._conn()
        try:
            r = conn.execute("SELECT * FROM demo_box WHERE session=? AND email=?",
                             (session, email.strip().lower())).fetchone()
            return dict(r) if r else None
        finally:
            conn.close()

    def update(self, session: str, email: str, **fields: Any) -> None:
        bad = set(fields) - set(COLUMNS)
        if bad:
            raise KeyError(f"unknown demo_box columns: {sorted(bad)}")
        if not fields:
            return
        sets = ", ".join(f"{k}=?" for k in fields)
        conn = self._conn()
        try:
            conn.execute(f"UPDATE demo_box SET {sets} WHERE session=? AND email=?",
                         (*fields.values(), session, email.strip().lower()))
        finally:
            conn.close()

    def set_present(self, session: str, emails_present: "set[str]") -> None:
        """Tick exactly ``emails_present``; untick the rest of the live rows."""
        want = {e.strip().lower() for e in emails_present}
        for r in self.rows(session, live_only=True):
            self.update(session, r["email"], present=1 if r["email"] in want else 0)
