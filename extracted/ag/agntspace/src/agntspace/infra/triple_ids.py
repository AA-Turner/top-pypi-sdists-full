"""Cross-process unique triple ids for the knowledge graph (2026-08-23).

Why this exists
---------------
``KnowledgeGraph`` assigns every new triple an integer ``id`` that becomes
``json_id`` in graph.db — the UNIQUE key the delta flusher upserts on
(``INSERT OR REPLACE``). Until 2026-08-23 that id came from a PROCESS-LOCAL
counter (``_next_triple_id``), seeded at boot as ``max(id) + 1`` from the
same graph.db in every process of the multiplexed stack (web + worker +
scheduler). Two processes minting a new triple each between restarts
therefore minted the SAME id for DIFFERENT facts, and the later flush
replaced the earlier process's row — permanently, because the next boot
reloads graph.db. Measured on the live vault: of 106 hippocampal triples
the light-dream runs claimed in one week, at most 25 rows existed; worker
KB-ingest rows stamped 16:03–16:14 sat at json_ids 14219–14231 while the
scheduler's dream rows stamped 16:01:20 sat at 14232–14233 — later in id,
earlier in time. Episodic memory was silently overwritten by KB ingest.

What this does
--------------
One monotonically increasing sequence lives IN graph.db (table
``id_sequences``). Every process claims ids from it in blocks (one tiny
``BEGIN IMMEDIATE`` transaction per block), so ids are unique across any
number of processes sharing the file. ``ensure_floor`` lets a loader
guarantee nothing below ``max(loaded id) + 1`` is ever handed out — by this
process OR a sibling — which is what keeps pre-allocator vaults safe on the
first boot after the upgrade.

The graph falls back to its local counter when no allocator is installed
(tests, CLI, single-process use): the pre-2026-08-23 behaviour, which is
correct whenever exactly one process writes.

The sink side of the fix is ``SqliteGraphSink._delta_sync_locked``: it now
refuses to overwrite a row it did not write, so even a process that failed
to wire the allocator cannot destroy a sibling's row — it loses its own,
loudly (ERROR log + ``triples_collided`` in the flush report).
"""

from __future__ import annotations

import logging
import sqlite3
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)

# Shared with infra/graph_db.py SCHEMA_DDL so the async boot schema init and
# this sync allocator agree on the table shape (both are IF NOT EXISTS).
ID_SEQUENCES_DDL = (
    "CREATE TABLE IF NOT EXISTS id_sequences ("
    " name TEXT PRIMARY KEY,"
    " next_value INTEGER NOT NULL)"
)
TRIPLE_SEQUENCE = "triple_id"

# Block size trades one small graph.db write transaction per N ids against
# gaps in the id space on restart (unused tail of a block is simply skipped —
# ids are identities, not a count). 1024 = a chat-heavy hour mints well under
# one block; a KB-ingest burst claims a few. arch:deterministic — engine
# tuning of a persistence primitive, not user-facing strategy.
DEFAULT_BLOCK_SIZE = 1024


class TripleIdAllocationError(RuntimeError):
    """graph.db could not hand out an id block (locked past busy_timeout,
    unwritable, schema missing). Raised, never swallowed: minting a
    possibly-colliding id silently is exactly the bug this module closes."""


class SqliteTripleIdAllocator:
    """Block-claiming id allocator over the ``id_sequences`` table in graph.db.

    Thread-safe within a process (one lock around the cursor + claim).
    ``peek()`` returns the id the next ``take()`` will return, which is what
    ``add_triple``'s contradiction path needs for ``superseded_by``.
    """

    def __init__(
        self,
        graph_path: Path | str,
        *,
        block_size: int = DEFAULT_BLOCK_SIZE,
        busy_timeout_ms: int = 10_000,
        sequence: str = TRIPLE_SEQUENCE,
    ) -> None:
        self._path = Path(graph_path)
        self._block = max(1, int(block_size))
        self._busy_ms = int(busy_timeout_ms)
        self._seq = sequence
        self._lock = threading.Lock()
        # Current claimed block is [_next, _hi); empty when _next >= _hi.
        self._next = 0
        self._hi = 0
        self._path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            conn.execute(ID_SEQUENCES_DDL)
            conn.execute(
                "INSERT OR IGNORE INTO id_sequences (name, next_value) VALUES (?, 1)",
                (self._seq,),
            )
            conn.commit()
        finally:
            conn.close()

    # ── public ──

    @property
    def block_size(self) -> int:
        return self._block

    def ensure_floor(self, value: int) -> None:
        """Guarantee no id below ``value`` is ever handed out — by this
        allocator or any sibling on the same graph.db. Idempotent; never
        lowers the sequence. Called by the graph loader with max(id)+1."""
        value = int(value)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "UPDATE id_sequences SET next_value = MAX(next_value, ?) WHERE name = ?",
                    (value, self._seq),
                )
                conn.commit()
            finally:
                conn.close()
            if self._next < value:
                if self._hi <= value:
                    # Whole block is below the floor — discard, claim fresh later.
                    self._next = self._hi = 0
                else:
                    # Block straddles the floor — skip the part below it.
                    self._next = value

    def peek(self) -> int:
        """The id the next ``take()`` returns (claims a block if needed)."""
        with self._lock:
            self._ensure_block_locked()
            return self._next

    def take(self) -> int:
        """Hand out the next id. Raises ``TripleIdAllocationError`` if graph.db
        cannot be reached — never returns a guess."""
        with self._lock:
            self._ensure_block_locked()
            value = self._next
            self._next += 1
            return value

    # ── internals ──

    def _connect(self) -> sqlite3.Connection:
        # autocommit mode: we issue BEGIN IMMEDIATE / COMMIT explicitly so the
        # claim is one short write transaction that waits (busy_timeout) for a
        # sibling's flush instead of failing on SQLITE_BUSY.
        conn = sqlite3.connect(str(self._path), isolation_level=None)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(f"PRAGMA busy_timeout={self._busy_ms}")
        return conn

    def _ensure_block_locked(self) -> None:
        if self._next < self._hi:
            return
        lo = self._claim_block()
        self._next, self._hi = lo, lo + self._block

    def _claim_block(self) -> int:
        last_exc: Exception | None = None
        for attempt in range(3):
            conn: sqlite3.Connection | None = None
            try:
                conn = self._connect()
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT next_value FROM id_sequences WHERE name = ?", (self._seq,)
                ).fetchone()
                if row is None:
                    lo = 1
                    conn.execute(
                        "INSERT INTO id_sequences (name, next_value) VALUES (?, ?)",
                        (self._seq, lo + self._block),
                    )
                else:
                    lo = int(row[0])
                    conn.execute(
                        "UPDATE id_sequences SET next_value = ? WHERE name = ?",
                        (lo + self._block, self._seq),
                    )
                conn.commit()
                return lo
            except sqlite3.Error as exc:
                last_exc = exc
                if conn is not None:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                time.sleep(0.05 * (attempt + 1))
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass
        log.error(
            "triple-id allocator: could not claim an id block from %s after 3 attempts "
            "(%s) — refusing to mint a possibly-colliding id",
            self._path, last_exc,
        )
        raise TripleIdAllocationError(
            f"could not claim a triple-id block from {self._path}: {last_exc}"
        ) from last_exc
