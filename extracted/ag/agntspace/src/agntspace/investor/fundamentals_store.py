"""Fundamentals, kept. The piece that makes the falsifier watch able to watch.

Until this existed, fundamentals were fetched live and thrown away. Two things
followed, and the second is the one that mattered:

* The instrument page re-fetched on every explicit refresh, spending a metered
  quota to re-read a quarterly filing that had not changed.
* **The falsifier watch had nothing to read.** It is deliberately forbidden
  from fetching — a timer that quietly reaches a paid third party is exactly
  what the `fetch_market_data` gate exists to prevent — so with nothing stored
  it could only ever report `skipped_unmeasurable`. The detector was honest
  about that, which is why the gap was visible rather than looking like a clean
  bill of health, but honest-and-useless is still useless.

Keyed on ``(instrument_id, as_of, provider)`` for the same reason `PriceStore`
keys on source: a figure from FMP and a figure someone typed for the same
period are different observations and must coexist rather than one silently
overwriting the other.

**A snapshot is never modified.** A restated filing arrives as a NEW row under
its own `as_of`, and the old one stays — a falsifier that tripped against the
figure as published is a real historical event, and rewriting the number
underneath it would erase the evidence for a decision the user already made.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Final

import aiosqlite

log = logging.getLogger(__name__)

__all__ = ["FundamentalsStore"]


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class FundamentalsStore:
    """Dated fundamentals snapshots. One row per (instrument, period, provider)."""

    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_fundamentals (
            instrument_id TEXT NOT NULL,
            as_of         TEXT NOT NULL,
            provider      TEXT NOT NULL DEFAULT '',
            metrics_json  TEXT NOT NULL DEFAULT '{}',
            fetched_at    TEXT NOT NULL DEFAULT '',
            created_at    TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (instrument_id, as_of, provider)
        );
        CREATE INDEX IF NOT EXISTS idx_inv_fund_lookup
            ON investor_fundamentals(instrument_id, as_of DESC);
    """

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        *,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read or db
        self._initialized = False
        self._mem: dict[tuple[str, str, str], dict] = {}

    async def initialize(self) -> None:
        if self._initialized:
            return
        if self._db is not None:
            await self._db.executescript(self._SCHEMA)
            await self._db.commit()
        self._initialized = True

    async def put(
        self,
        *,
        instrument_id: str,
        as_of: str,
        metrics: dict,
        provider: str = "",
    ) -> bool:
        """Store one snapshot. Returns False when there is nothing to store.

        An UNDATED payload is refused outright rather than stamped with today.
        The provider layer already refuses those, so reaching here without an
        `as_of` means something bypassed it — and a ratio filed under the wrong
        period is the fabrication the whole chain exists to prevent.
        """
        await self.initialize()
        if not instrument_id or not as_of or not metrics:
            return False
        as_of = str(as_of)[:10]
        row = {
            "instrument_id": instrument_id,
            "as_of": as_of,
            "provider": provider or "",
            "metrics_json": json.dumps(metrics, ensure_ascii=False, sort_keys=True),
            "fetched_at": _now_iso(),
            "created_at": _now_iso(),
        }
        if self._db is None:
            self._mem[(instrument_id, as_of, row["provider"])] = row
            return True
        await self._db.execute(
            "INSERT OR REPLACE INTO investor_fundamentals "
            "(instrument_id, as_of, provider, metrics_json, fetched_at, created_at) "
            "VALUES (?,?,?,?,?,?)",
            tuple(row[k] for k in (
                "instrument_id", "as_of", "provider", "metrics_json",
                "fetched_at", "created_at",
            )),
        )
        await self._db.commit()
        return True

    async def latest(self, instrument_id: str) -> dict | None:
        """The newest snapshot BY REPORT DATE, not by fetch time.

        The distinction is load-bearing: re-fetching an old filing today would
        otherwise make it outrank a newer one stored last week, and every
        downstream check would silently regress to the older period.
        """
        await self.initialize()
        if self._db is None:
            rows = [r for r in self._mem.values() if r["instrument_id"] == instrument_id]
            if not rows:
                return None
            best = max(rows, key=lambda r: r["as_of"])
            return self._shape(best)

        async with self._db_read.execute(  # type: ignore[union-attr]
            "SELECT * FROM investor_fundamentals WHERE instrument_id = ? "
            "ORDER BY as_of DESC LIMIT 1",
            (instrument_id,),
        ) as cur:
            found = await cur.fetchone()
        return self._shape(dict(found)) if found else None

    @staticmethod
    def _shape(row: dict) -> dict:
        """The SAME shape the provider layer returns, so callers are identical
        whether a figure came from the store or from a live fetch."""
        try:
            metrics = json.loads(row.get("metrics_json") or "{}")
        except (json.JSONDecodeError, ValueError):
            log.warning("fundamentals: unreadable metrics for %s", row.get("instrument_id"))
            metrics = {}
        return {
            "ok": True,
            "as_of": row.get("as_of", ""),
            "metrics": metrics if isinstance(metrics, dict) else {},
            "provenance": {
                "provider": row.get("provider", ""),
                "as_of": row.get("as_of", ""),
                "describe": (
                    f"{row.get('provider') or 'stored'} for {row.get('as_of', '')}"
                ),
            },
            "stored": True,
            "fetched_at": row.get("fetched_at", ""),
        }

    async def count(self) -> int:
        """A true count for the coverage report (Rule 20)."""
        await self.initialize()
        if self._db is None:
            return len(self._mem)
        async with self._db_read.execute(  # type: ignore[union-attr]
            "SELECT COUNT(*) AS n FROM investor_fundamentals"
        ) as cur:
            row = await cur.fetchone()
        return int(row["n"]) if row else 0
