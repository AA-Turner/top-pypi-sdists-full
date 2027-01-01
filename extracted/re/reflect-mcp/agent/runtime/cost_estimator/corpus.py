# @scry.bind impl~ce010003 design.cost-estimator-api~fdf6a34e#1
"""Local sqlite mirror of the customer-facing estimator corpus.

Mirrors design §1's D1 schema (with the columns Phase 1 actually
populates), so the publish/query code paths target the same
shape whether the backing store is local sqlite or remote D1. A
future ``D1Corpus`` implementation can satisfy the same writer +
reader surface this module exposes.

Phase 1 storage decisions:
  - Sqlite at ``agent/runtime/state.db``, table
    ``estimator_corpus``. Matches the storage policy convention
    of operational data living in state.db.
  - Schema columns ``node_id``, ``key_owner`` are present but
    default to ``NULL`` / ``'reflect'``. Multi-node cluster
    support is the D1 step.

Why mirror the D1 shape locally rather than ship one schema for
local and another for D1: the cost-estimator API endpoint must
return the same result whether it reads from local sqlite (when
running inside the substrate, e.g. for substrate-self-scoping
estimates) or from D1 (when serving customers). Schema parity
keeps the estimator code path single.
"""

from __future__ import annotations

import hashlib
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional


ESTIMATOR_SCHEMA_DDL = """
CREATE TABLE IF NOT EXISTS estimator_corpus (
    id                  TEXT PRIMARY KEY,
    source              TEXT NOT NULL,
    node_id             TEXT,
    tenant_id_hash      TEXT NOT NULL,
    scope_label         TEXT NOT NULL,
    scope_summary       TEXT,
    cost_usd            REAL NOT NULL,
    wakes               INTEGER,
    wall_clock_hours    REAL,
    wake_time_hours     REAL,
    turns               INTEGER,
    tokens_input        INTEGER,
    tokens_output       INTEGER,
    model               TEXT,
    closed_at           TEXT NOT NULL,
    published_at        TEXT NOT NULL,
    key_owner           TEXT NOT NULL DEFAULT 'reflect',
    corpus_weight       REAL DEFAULT 1.0
);

CREATE INDEX IF NOT EXISTS estimator_corpus__scope_label
    ON estimator_corpus (scope_label);

CREATE INDEX IF NOT EXISTS estimator_corpus__closed_at
    ON estimator_corpus (closed_at);

CREATE INDEX IF NOT EXISTS estimator_corpus__source
    ON estimator_corpus (source);
"""


# Tenant-id salt. Per design §3c the salt is a per-deployment
# secret; for Phase 1 local-only use, a stable default suffices.
# Substrate-level config can override via the env var below.
import os
_DEFAULT_TENANT_HASH_SALT = "reflection-corpus-v1"
_TENANT_HASH_SALT = os.environ.get(
    "REFLECT_CORPUS_TENANT_SALT", _DEFAULT_TENANT_HASH_SALT
)


def hash_tenant_id(tenant_id: str, salt: str = _TENANT_HASH_SALT) -> str:
    """SHA-256 of ``tenant_id || salt``, hex-encoded (design §3c).

    The corpus never stores raw tenant_id values. The hash is
    deterministic per salt, which means two close-outs of the
    same tenant produce the same hash — preserving the "have we
    seen this tenant before?" signal — without leaking the raw
    identifier.
    """
    h = hashlib.sha256()
    h.update(tenant_id.encode("utf-8"))
    h.update(b"\x00")
    h.update(salt.encode("utf-8"))
    return h.hexdigest()


@dataclass(frozen=True)
class CorpusRow:
    """One row in the estimator_corpus table.

    Construction is via ``CorpusRow.from_marker(...)`` or the
    direct constructor for tests; persisted via
    ``SqliteCorpus.upsert``.
    """

    id: str
    source: str
    node_id: Optional[str]
    tenant_id_hash: str
    scope_label: str
    scope_summary: Optional[str]
    cost_usd: float
    wakes: Optional[int]
    wall_clock_hours: Optional[float]
    wake_time_hours: Optional[float]
    turns: Optional[int]
    tokens_input: Optional[int]
    tokens_output: Optional[int]
    model: Optional[str]
    closed_at: str
    published_at: str
    key_owner: str = "reflect"
    corpus_weight: float = 1.0


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SqliteCorpus:
    """Sqlite-backed local corpus store.

    Mirrors the D1 shape so the publisher and estimator paths
    are identical regardless of backing store. The connection is
    long-lived; the substrate's wake loop creates one corpus
    instance and reuses it across wakes.
    """

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(ESTIMATOR_SCHEMA_DDL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ------------------------------------------------------------------
    # Writer surface
    # ------------------------------------------------------------------

    def upsert(self, row: CorpusRow) -> None:
        """Insert or replace a corpus row, keyed on ``id``.

        Per design §2a "publish failure is non-blocking" — the
        upsert is the substantive write; failure here surfaces
        to the publisher and is captured in ``PublishOutcome``.
        """
        self.conn.execute(
            """
            INSERT INTO estimator_corpus (
                id, source, node_id, tenant_id_hash,
                scope_label, scope_summary, cost_usd,
                wakes, wall_clock_hours, wake_time_hours, turns,
                tokens_input, tokens_output, model,
                closed_at, published_at, key_owner, corpus_weight
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                      ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                source=excluded.source,
                node_id=excluded.node_id,
                tenant_id_hash=excluded.tenant_id_hash,
                scope_label=excluded.scope_label,
                scope_summary=excluded.scope_summary,
                cost_usd=excluded.cost_usd,
                wakes=excluded.wakes,
                wall_clock_hours=excluded.wall_clock_hours,
                wake_time_hours=excluded.wake_time_hours,
                turns=excluded.turns,
                tokens_input=excluded.tokens_input,
                tokens_output=excluded.tokens_output,
                model=excluded.model,
                closed_at=excluded.closed_at,
                published_at=excluded.published_at,
                key_owner=excluded.key_owner,
                corpus_weight=excluded.corpus_weight
            """,
            (
                row.id, row.source, row.node_id, row.tenant_id_hash,
                row.scope_label, row.scope_summary, row.cost_usd,
                row.wakes, row.wall_clock_hours, row.wake_time_hours,
                row.turns, row.tokens_input, row.tokens_output,
                row.model, row.closed_at, row.published_at,
                row.key_owner, row.corpus_weight,
            ),
        )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Reader surface — used by Estimator
    # ------------------------------------------------------------------

    def rows_by_label(
        self, scope_label: str, *, key_owner: Optional[str] = None
    ) -> list[CorpusRow]:
        """Return all corpus rows matching ``scope_label``.

        Optional ``key_owner`` filter — used by the estimator to
        weight gateway_customer rows higher for customer-facing
        requests (Phase 1 only has 'reflect'-owned rows, so this
        is mostly forward compat).
        """
        if key_owner is None:
            cur = self.conn.execute(
                "SELECT * FROM estimator_corpus WHERE scope_label = ? "
                "ORDER BY closed_at DESC",
                (scope_label,),
            )
        else:
            cur = self.conn.execute(
                "SELECT * FROM estimator_corpus "
                "WHERE scope_label = ? AND key_owner = ? "
                "ORDER BY closed_at DESC",
                (scope_label, key_owner),
            )
        return [_row_from_cursor(r) for r in cur.fetchall()]

    def all_rows(self) -> list[CorpusRow]:
        cur = self.conn.execute(
            "SELECT * FROM estimator_corpus ORDER BY closed_at DESC"
        )
        return [_row_from_cursor(r) for r in cur.fetchall()]

    def count_by_source(self) -> dict[str, int]:
        cur = self.conn.execute(
            "SELECT source, COUNT(*) FROM estimator_corpus "
            "GROUP BY source"
        )
        return {row[0]: int(row[1]) for row in cur.fetchall()}

    def total_rows(self) -> int:
        cur = self.conn.execute("SELECT COUNT(*) FROM estimator_corpus")
        return int(cur.fetchone()[0])

    def fetch_by_id(self, id_: str) -> Optional[CorpusRow]:
        cur = self.conn.execute(
            "SELECT * FROM estimator_corpus WHERE id = ?",
            (id_,),
        )
        row = cur.fetchone()
        if not row:
            return None
        return _row_from_cursor(row)


def _row_from_cursor(r: tuple) -> CorpusRow:
    """Convert a SELECT * tuple to a CorpusRow.

    Centralized for index-stability — adding a column means
    updating both the DDL and this one function.
    """
    return CorpusRow(
        id=r[0],
        source=r[1],
        node_id=r[2],
        tenant_id_hash=r[3],
        scope_label=r[4],
        scope_summary=r[5],
        cost_usd=float(r[6]),
        wakes=r[7],
        wall_clock_hours=r[8],
        wake_time_hours=r[9],
        turns=r[10],
        tokens_input=r[11],
        tokens_output=r[12],
        model=r[13],
        closed_at=r[14],
        published_at=r[15],
        key_owner=r[16] or "reflect",
        corpus_weight=float(r[17]) if r[17] is not None else 1.0,
    )


__all__ = [
    "CorpusRow",
    "ESTIMATOR_SCHEMA_DDL",
    "SqliteCorpus",
    "hash_tenant_id",
]
