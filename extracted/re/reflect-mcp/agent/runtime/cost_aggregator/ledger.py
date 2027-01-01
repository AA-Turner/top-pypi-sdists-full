# @scry.bind impl~ca010004 design.transcript-cost-aggregator~748c9396#3
# @scry.bind impl~ca010005 spec.deliverable~5af0b171#FR1
"""Sqlite-backed wake-cost ledger.

Implements the durable per-wake row schema described in design
§3 (a subset for Phase 1) and satisfies the
``agent.runtime.deliverable.f_actuals.Ledger`` protocol — so the
deliverable primitive's at-close ``aggregate_actuals`` flow can
read real per-wake costs from real transcripts.

Phase 1 schema (sqlite, one table ``wake_cost`` in
``agent/runtime/state.db`` by default):

  wake_id                  TEXT NOT NULL
  track                    TEXT NOT NULL
    PRIMARY KEY            (wake_id, track)
  tenant_id                TEXT NOT NULL DEFAULT 'internal'
  deliverable_id           TEXT          (nullable — attribution
                                          may resolve later)
  started_at               TEXT NOT NULL  (ISO 8601 UTC)
  ended_at                 TEXT NOT NULL  (ISO 8601 UTC)
  primary_model            TEXT NOT NULL
  input_tokens             INTEGER NOT NULL
  cache_creation_5m_tokens INTEGER NOT NULL
  cache_creation_1h_tokens INTEGER NOT NULL
  cache_read_tokens        INTEGER NOT NULL
  output_tokens            INTEGER NOT NULL
  assistant_turns          INTEGER NOT NULL
  peak_context_tokens      INTEGER NOT NULL
  cost_usd                 REAL          (nullable — NULL = unknown model)
  computed_at              TEXT NOT NULL  (ISO 8601 UTC)
  transcript_present       INTEGER NOT NULL DEFAULT 1

Multi-tenant rate cards, customer-price markup, and the
``cost_by_model`` side table from §3 are deferred to Phase 3 per
the directive's Phase 1 framing — the foundation primitive plus
internal-only flow is what unblocks the deliverable primitive's
at-close actuals.

The ledger does NOT attribute wakes to deliverables on its own.
Attribution is owned by the deliverable primitive's
``c_attribution`` / ``d_ambient`` / ``e_wake_hook`` modules. The
ledger only stores the resolution they produce, via
``set_deliverable_id(wake_id, track, deliverable_id)``. This
honors the F-J boundary called out in ``f_actuals.py``: F never
mutates the ledger; the aggregator (this module's caller) is the
writer.

PK migration history (2026-05-20): the original Phase 1 schema
used ``wake_id TEXT PRIMARY KEY``, which collapsed rows when two
tracks fired at the same wall-clock second. Confirmed via the
2026-05-20T13:08 backfill audit: ~5,500 of 12,153 substrate wakes
collided, ~$2,128 of cost silently dropped. The PK is now compound
``(wake_id, track)``; ``set_deliverable_id`` and ``fetch_row``
require ``track`` because a bare ``wake_id`` is ambiguous.  See
[agent/runtime/cost_aggregator/migrations/](/agent/runtime/cost_aggregator/migrations/)
for the one-shot rebuild script.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from agent.runtime.deliverable.f_actuals import Ledger, WakeRecord


# Schema DDL kept in one string so callers can re-create on
# scratch DBs in tests.
SCHEMA_DDL = """
CREATE TABLE IF NOT EXISTS wake_cost (
    wake_id                   TEXT NOT NULL,
    track                     TEXT NOT NULL,
    tenant_id                 TEXT NOT NULL DEFAULT 'internal',
    deliverable_id            TEXT,
    started_at                TEXT NOT NULL,
    ended_at                  TEXT NOT NULL,
    primary_model             TEXT NOT NULL,
    input_tokens              INTEGER NOT NULL,
    cache_creation_5m_tokens  INTEGER NOT NULL,
    cache_creation_1h_tokens  INTEGER NOT NULL,
    cache_read_tokens         INTEGER NOT NULL,
    output_tokens             INTEGER NOT NULL,
    assistant_turns           INTEGER NOT NULL,
    peak_context_tokens       INTEGER NOT NULL,
    cost_usd                  REAL,
    computed_at               TEXT NOT NULL,
    transcript_present        INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (wake_id, track)
);

CREATE INDEX IF NOT EXISTS wake_cost__deliverable_id
    ON wake_cost (deliverable_id);

CREATE INDEX IF NOT EXISTS wake_cost__track_started_at
    ON wake_cost (track, started_at);

-- Note: the compound PRIMARY KEY (wake_id, track) gives SQLite an
-- implicit index whose leading column is wake_id, so cross-track
-- lookups by wake_id alone (debugging, audit) still seek efficiently
-- via that index.  Callers should still prefer (wake_id, track)
-- where they know the track — same-second collisions across tracks
-- are routine and a wake_id-only lookup returns multiple rows.
"""


@dataclass(frozen=True)
class WakeCostRow:
    """A single row in the wake_cost table.

    Mirrors the schema exactly. Constructed by ``process_wake``
    and persisted via ``SqliteLedger.upsert``.
    """

    wake_id: str
    track: str
    tenant_id: str
    deliverable_id: Optional[str]
    started_at: str
    ended_at: str
    primary_model: str
    input_tokens: int
    cache_creation_5m_tokens: int
    cache_creation_1h_tokens: int
    cache_read_tokens: int
    output_tokens: int
    assistant_turns: int
    peak_context_tokens: int
    cost_usd: Optional[float]  # None = unknown model at compute time
    computed_at: str
    transcript_present: bool = True


def _parse_iso_utc(text: str) -> datetime:
    """Parse an ISO 8601 ``...Z`` timestamp to a tz-aware UTC dt.

    Mirrors the convention used elsewhere in the substrate
    (g_closeout.py ``_parse_opened_at``).
    """
    raw = text.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class SqliteLedger:
    """SQLite implementation of the wake_cost ledger.

    Satisfies the ``agent.runtime.deliverable.f_actuals.Ledger``
    protocol: ``iter_wakes_for_deliverable(deliverable_id)``
    yields ``WakeRecord`` objects the deliverable primitive's
    actuals aggregator can consume.

    Writers (``upsert``, ``set_deliverable_id``) live alongside
    the read path because Phase 1 has exactly one writer (the
    aggregator) and many readers (F + the estimator + admin
    tools). Splitting them into separate classes is over-design
    for the current shape.
    """

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connect_and_init()

    def _connect_and_init(self) -> None:
        """Open the connection and ensure schema is in place.

        Uses a long-lived connection; sqlite3 module-level GIL
        serialization is sufficient for the aggregator's single-
        writer model.
        """
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        # executescript() to handle the multi-statement DDL.
        self.conn.executescript(SCHEMA_DDL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ------------------------------------------------------------------
    # Writer surface
    # ------------------------------------------------------------------

    def upsert(self, row: WakeCostRow) -> None:
        """Insert or replace a wake_cost row.

        Idempotent: re-running the aggregator over the same
        transcript produces the same row (cost is deterministic).
        Conflict resolution keys on the compound
        ``(wake_id, track)`` per the schema's PRIMARY KEY — two
        rows with the same ``wake_id`` but different ``track``
        coexist.  This is the post-migration shape; the original
        Phase 1 schema collapsed such rows on ``wake_id`` alone
        and silently dropped substrate cost when two tracks fired
        at the same second.
        """
        self.conn.execute(
            """
            INSERT INTO wake_cost (
                wake_id, track, tenant_id, deliverable_id,
                started_at, ended_at, primary_model,
                input_tokens, cache_creation_5m_tokens,
                cache_creation_1h_tokens, cache_read_tokens,
                output_tokens, assistant_turns,
                peak_context_tokens, cost_usd,
                computed_at, transcript_present
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                      ?, ?, ?)
            ON CONFLICT(wake_id, track) DO UPDATE SET
                tenant_id=excluded.tenant_id,
                deliverable_id=excluded.deliverable_id,
                started_at=excluded.started_at,
                ended_at=excluded.ended_at,
                primary_model=excluded.primary_model,
                input_tokens=excluded.input_tokens,
                cache_creation_5m_tokens=excluded.cache_creation_5m_tokens,
                cache_creation_1h_tokens=excluded.cache_creation_1h_tokens,
                cache_read_tokens=excluded.cache_read_tokens,
                output_tokens=excluded.output_tokens,
                assistant_turns=excluded.assistant_turns,
                peak_context_tokens=excluded.peak_context_tokens,
                cost_usd=excluded.cost_usd,
                computed_at=excluded.computed_at,
                transcript_present=excluded.transcript_present
            """,
            (
                row.wake_id,
                row.track,
                row.tenant_id,
                row.deliverable_id,
                row.started_at,
                row.ended_at,
                row.primary_model,
                row.input_tokens,
                row.cache_creation_5m_tokens,
                row.cache_creation_1h_tokens,
                row.cache_read_tokens,
                row.output_tokens,
                row.assistant_turns,
                row.peak_context_tokens,
                row.cost_usd,
                row.computed_at,
                1 if row.transcript_present else 0,
            ),
        )
        self.conn.commit()

    def set_deliverable_id(
        self,
        wake_id: str,
        track: str,
        deliverable_id: Optional[str],
    ) -> None:
        """Set / clear the deliverable_id on one wake row.

        Called by the deliverable primitive's attribution layer
        when a wake is reclassified — e.g. an ambient wake later
        rolled into a declared deliverable. Idempotent.

        ``track`` is required: the compound PK ``(wake_id, track)``
        means a bare ``wake_id`` is ambiguous when two tracks fire
        at the same second. Callers must therefore know which
        track's row they intend to mutate; attribution that does
        not know the track cannot honestly attribute the cost.
        """
        self.conn.execute(
            "UPDATE wake_cost SET deliverable_id = ? "
            "WHERE wake_id = ? AND track = ?",
            (deliverable_id, wake_id, track),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Reader surface — satisfies f_actuals.Ledger protocol
    # ------------------------------------------------------------------

    def iter_wakes_for_deliverable(
        self, deliverable_id: str
    ) -> Iterable[WakeRecord]:
        """Yield ``WakeRecord`` instances for one deliverable.

        Implementation of the ``f_actuals.Ledger`` protocol. The
        projection drops the rate-card / per-model breakouts F
        does not consume; cost_usd is whichever single basis the
        Phase 1 ledger writes (Anthropic list).
        """
        cur = self.conn.execute(
            """
            SELECT wake_id, track, started_at, ended_at,
                   cost_usd, assistant_turns,
                   input_tokens, output_tokens
            FROM wake_cost
            WHERE deliverable_id = ?
            """,
            (deliverable_id,),
        )
        for row in cur:
            yield WakeRecord(
                wake_id=row[0],
                track=row[1],
                started_at=_parse_iso_utc(row[2]),
                ended_at=_parse_iso_utc(row[3]),
                # NULL cost_usd (unknown model) becomes 0.0 in the
                # WakeRecord interface so the deliverable actuals
                # aggregator can still sum without crashing. The
                # NULL is preserved in the ledger itself; this
                # adapter converts to float for the protocol.
                cost_usd=float(row[4]) if row[4] is not None else 0.0,
                assistant_turns=int(row[5]),
                tokens_input=int(row[6]),
                tokens_output=int(row[7]),
                # external_calls not yet recorded; defaults to 0.
                external_calls=0,
            )

    def fetch_row(
        self, wake_id: str, track: str
    ) -> Optional[WakeCostRow]:
        """Return the row for ``(wake_id, track)``, or None if absent.

        Used by the aggregator's idempotency check and by the
        conformance tests. ``track`` is required because the
        compound PK ``(wake_id, track)`` means a bare ``wake_id``
        can match multiple rows when two tracks fire at the same
        second.
        """
        cur = self.conn.execute(
            """
            SELECT wake_id, track, tenant_id, deliverable_id,
                   started_at, ended_at, primary_model,
                   input_tokens, cache_creation_5m_tokens,
                   cache_creation_1h_tokens, cache_read_tokens,
                   output_tokens, assistant_turns,
                   peak_context_tokens, cost_usd,
                   computed_at, transcript_present
            FROM wake_cost
            WHERE wake_id = ? AND track = ?
            """,
            (wake_id, track),
        )
        row = cur.fetchone()
        if not row:
            return None
        return WakeCostRow(
            wake_id=row[0],
            track=row[1],
            tenant_id=row[2],
            deliverable_id=row[3],
            started_at=row[4],
            ended_at=row[5],
            primary_model=row[6],
            input_tokens=int(row[7]),
            cache_creation_5m_tokens=int(row[8]),
            cache_creation_1h_tokens=int(row[9]),
            cache_read_tokens=int(row[10]),
            output_tokens=int(row[11]),
            assistant_turns=int(row[12]),
            peak_context_tokens=int(row[13]),
            cost_usd=float(row[14]) if row[14] is not None else None,
            computed_at=row[15],
            transcript_present=bool(row[16]),
        )

    # ------------------------------------------------------------------
    # Aggregate queries (used by estimator + ad-hoc inspection)
    # ------------------------------------------------------------------

    def sum_cost_by_deliverable(self, deliverable_id: str) -> float:
        """Sum cost_usd for one deliverable. Used in conformance."""
        cur = self.conn.execute(
            "SELECT COALESCE(SUM(cost_usd), 0.0) FROM wake_cost "
            "WHERE deliverable_id = ?",
            (deliverable_id,),
        )
        return float(cur.fetchone()[0])

    def count_for_deliverable(self, deliverable_id: str) -> int:
        cur = self.conn.execute(
            "SELECT COUNT(*) FROM wake_cost WHERE deliverable_id = ?",
            (deliverable_id,),
        )
        return int(cur.fetchone()[0])


__all__ = [
    "SCHEMA_DDL",
    "SqliteLedger",
    "WakeCostRow",
]
