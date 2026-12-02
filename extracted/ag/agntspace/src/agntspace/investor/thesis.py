"""The decision journal — why you bought it, and what would prove you wrong.

This is the part of the module no commercial terminal has. Bloomberg tells you
what a security did; nothing tells you what *you* believed at the time, or
whether the reason still holds. A portfolio without this is a list of positions
whose rationale lives in memory, which is the same as nowhere.

Three shapes, and the differences between them are the whole design:

* **``Thesis``** — free markdown. Deliberately unstructured, because structured
  investment-case forms get abandoned within two entries; the friction has to
  be near zero or the journal simply does not get written.
* **``Falsifier``** — structured, because this is the half that must be
  *checkable*. A plain-language statement of what would prove the thesis wrong,
  a cadence to re-check it, and a status. Written at buy time, when you are
  honest, and shown at review time, when you are not.
* **``ThesisEntry``** — the IMMUTABLE journal. Append-only, with a **required**
  rationale and a valuation snapshot taken at that moment.

Four invariants, each of which exists because the obvious alternative destroys
the point of keeping a journal at all:

1. **Entries are never edited or deleted.** A correction is a new entry. A
   journal you can revise is a journal that will be revised to match the
   outcome, and then it records nothing but hindsight.
2. **An empty rationale is REFUSED.** Not defaulted, not "(none)". Refusing it
   *is* the feature — the two minutes of discomfort writing it down is the
   entire value, and a system that lets you skip it has silently opted you out.
3. **A valuation snapshot is stored on the entry.** Without it, a later reader
   judges a decision knowing what happened next, and every past decision looks
   obvious or idiotic. The snapshot is what makes the journal readable years
   later.
4. **Review has exactly three exits — still_holds / revise / falsified — and
   no "dismiss".** "I am holding anyway" is a legitimate, common and honest
   answer; it must be RECORDED rather than prevented. A dismiss button would
   let the uncomfortable reviews vanish, which are exactly the ones worth
   having on record.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

from agntspace.investor.types import new_id

if TYPE_CHECKING:
    import aiosqlite

log = logging.getLogger(__name__)

__all__ = [
    "REVIEW_VERDICTS",
    "Falsifier",
    "Thesis",
    "ThesisEntry",
    "ThesisStore",
    "ThesisValidationError",
]

# A CLOSED vocabulary, and the absence of "dismiss" is deliberate — see the
# module docstring. Widening this is a product decision, not a config tweak.
REVIEW_VERDICTS: Final[tuple[str, ...]] = ("still_holds", "revise", "falsified")

ENTRY_KINDS: Final[tuple[str, ...]] = (
    "opened",     # the thesis was written (usually at buy time)
    "review",     # a scheduled or ad-hoc re-check, carrying a verdict
    "revision",   # the case itself was rewritten
    "falsifier_tripped",
    "note",
)

FALSIFIER_STATUSES: Final[tuple[str, ...]] = ("open", "tripped", "retired")


class ThesisValidationError(ValueError):
    """A write the journal refuses. The refusal is the feature."""


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class Falsifier:
    """What would prove the thesis wrong, in plain language.

    ``cadence_days`` is how often it is worth re-checking — a covenant test is
    quarterly, a competitive-moat claim is annual. It drives the review queue,
    which is what stops the journal from being write-only.
    """

    falsifier_id: str
    thesis_id: str
    statement: str
    cadence_days: int = 90
    status: str = "open"
    last_checked: str = ""
    tripped_at: str = ""
    note: str = ""
    created_at: str = ""
    #: "user" or "agent". Never inferred — see the migration note.
    author: str = "user"
    #: Optional machine check. All three or none; a metric with no threshold
    #: cannot fire, and a threshold with no metric has nothing to read.
    metric: str = ""
    comparator: str = ""
    threshold: str = ""

    def is_due(self, today: str) -> bool:
        """Due when never checked, or when the cadence has elapsed.

        A tripped or retired falsifier is never "due" — it has already had its
        answer, and re-queuing it would bury the ones still awaiting one.
        """
        if self.status != "open":
            return False
        if not self.last_checked:
            return True
        try:
            last = datetime.fromisoformat(self.last_checked[:10]).date()
            now = datetime.fromisoformat(today[:10]).date()
        except ValueError:
            return True
        return (now - last).days >= max(1, int(self.cadence_days))


@dataclass(frozen=True, slots=True)
class ThesisEntry:
    """One immutable journal row. There is deliberately no update path."""

    entry_id: str
    thesis_id: str
    entry_date: str
    kind: str
    rationale: str
    verdict: str = ""
    valuation_snapshot: dict = field(default_factory=dict)
    txn_id: str = ""
    falsifier_id: str = ""
    created_at: str = ""


@dataclass(frozen=True, slots=True)
class Thesis:
    thesis_id: str
    instrument_id: str
    title: str = ""
    body_md: str = ""
    account_id: str = ""
    status: str = "active"
    opened_date: str = ""
    closed_date: str = ""
    created_at: str = ""
    updated_at: str = ""
    #: Provenance for the ROW, never prose the user reads. The demo marker
    #: lived inside `body_md` because there was nowhere else to put it, which
    #: rendered `_agntspace:demo — example data._` in the middle of the
    #: thesis text on the page. A field the UI never displays is where an
    #: internal token belongs.
    notes: str = ""
    #: "user" or "agent" — never inferred. An agent-drafted thesis quoted back
    #: months later as "your reasoning" is a false memory the user cannot tell
    #: from a real one, so the distinction is stored, not reconstructed.
    author: str = "user"


class ThesisStore:
    """SQL-primary. The markdown mirror is generated by ``investor/storage.py``."""

    _SCHEMA: Final[str] = """
        CREATE TABLE IF NOT EXISTS investor_theses (
            thesis_id     TEXT PRIMARY KEY,
            instrument_id TEXT NOT NULL,
            account_id    TEXT NOT NULL DEFAULT '',
            title         TEXT NOT NULL DEFAULT '',
            body_md       TEXT NOT NULL DEFAULT '',
            status        TEXT NOT NULL DEFAULT 'active',
            notes         TEXT NOT NULL DEFAULT '',
            opened_date   TEXT NOT NULL DEFAULT '',
            closed_date   TEXT NOT NULL DEFAULT '',
            created_at    TEXT NOT NULL DEFAULT '',
            updated_at    TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_thesis_instrument
            ON investor_theses(instrument_id);

        CREATE TABLE IF NOT EXISTS investor_falsifiers (
            falsifier_id TEXT PRIMARY KEY,
            thesis_id    TEXT NOT NULL,
            statement    TEXT NOT NULL,
            cadence_days INTEGER NOT NULL DEFAULT 90,
            status       TEXT NOT NULL DEFAULT 'open',
            last_checked TEXT NOT NULL DEFAULT '',
            tripped_at   TEXT NOT NULL DEFAULT '',
            note         TEXT NOT NULL DEFAULT '',
            created_at   TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_falsifier_thesis
            ON investor_falsifiers(thesis_id);

        -- Append-only. There is no UPDATE and no DELETE anywhere in this
        -- module for this table, and that is the point: a journal you can
        -- revise records hindsight, not judgement.
        CREATE TABLE IF NOT EXISTS investor_thesis_entries (
            entry_id           TEXT PRIMARY KEY,
            thesis_id          TEXT NOT NULL,
            entry_date         TEXT NOT NULL,
            kind               TEXT NOT NULL DEFAULT 'note',
            rationale          TEXT NOT NULL,
            verdict            TEXT NOT NULL DEFAULT '',
            valuation_snapshot TEXT NOT NULL DEFAULT '',
            txn_id             TEXT NOT NULL DEFAULT '',
            falsifier_id       TEXT NOT NULL DEFAULT '',
            created_at         TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_inv_entry_thesis
            ON investor_thesis_entries(thesis_id, entry_date);
    """

    # Additive ALTERs, applied idempotently at boot. Schema evolution is
    # infrastructure, not a policy anyone would want to tune.
    _MIGRATIONS: Final[tuple[str, ...]] = (  # arch:deterministic — DDL, not strategy
        # Existing vaults carry the demo marker inside body_md; `remove_marked`
        # still matches either, so this is additive and needs no backfill.
        "ALTER TABLE investor_theses ADD COLUMN notes TEXT NOT NULL DEFAULT ''",
        # WHO wrote this. Defaults to 'user' because every row that predates
        # this column WAS written by the user — backfilling them as 'agent'
        # would retroactively disown the user's own words, which is worse than
        # the gap it fixes.
        #
        # The distinction is load-bearing: an agent-drafted thesis quoted back
        # months later as "your reasoning" is a false memory the user cannot
        # tell from a real one. Every surface renders the difference.
        "ALTER TABLE investor_theses ADD COLUMN author TEXT NOT NULL DEFAULT 'user'",
        "ALTER TABLE investor_falsifiers ADD COLUMN author TEXT NOT NULL DEFAULT 'user'",
        # A falsifier that can CHECK ITSELF. Optional by design — prose remains
        # first-class, because most things worth being wrong about cannot be
        # reduced to a number. But a falsifier only a human can evaluate is one
        # that gets evaluated exactly as often as the human remembers to.
        "ALTER TABLE investor_falsifiers ADD COLUMN metric TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE investor_falsifiers ADD COLUMN comparator TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE investor_falsifiers ADD COLUMN threshold TEXT NOT NULL DEFAULT ''",
    )

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        *,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        self._db_read = db_read or db
        self._initialized = False
        self._lock = asyncio.Lock()
        self._mem_theses: dict[str, dict] = {}
        self._mem_falsifiers: dict[str, dict] = {}
        self._mem_entries: dict[str, dict] = {}

    async def initialize(self) -> None:
        if self._initialized:
            return
        if self._db is not None:
            await self._db.executescript(self._SCHEMA)
            for stmt in self._MIGRATIONS:
                try:
                    await self._db.execute(stmt)
                except Exception:  # noqa: BLE001 — already applied
                    log.debug("thesis store migration no-op: %s", stmt, exc_info=True)
            await self._db.commit()
        self._initialized = True

    # ── writes ───────────────────────────────────────────────────────────

    @staticmethod
    def _require_rationale(rationale: str) -> str:
        """Refuse an empty rationale. This is the feature, not a validation.

        Whitespace-only is empty. A journal that accepts "" has quietly opted
        the user out of the only part of the exercise that produces value.
        """
        text = (rationale or "").strip()
        if not text:
            raise ThesisValidationError(
                "a rationale is required — writing down WHY is the entire point "
                "of the journal, and an entry without one records nothing that "
                "a later reader can weigh"
            )
        return text

    async def create_thesis(
        self,
        *,
        instrument_id: str,
        rationale: str,
        title: str = "",
        body_md: str = "",
        account_id: str = "",
        opened_date: str = "",
        txn_id: str = "",
        valuation_snapshot: dict | None = None,
        notes: str = "",
        author: str = "user",
    ) -> str:
        """Open a thesis AND its first journal entry, atomically.

        The two are inseparable: a thesis with no opening entry has no dated
        rationale, which is the one thing the journal exists to preserve.
        """
        await self.initialize()
        if not instrument_id:
            raise ThesisValidationError("a thesis must be about an instrument")
        text = self._require_rationale(rationale)
        now = _now_iso()
        thesis_id = new_id("th_")
        row = {
            "thesis_id": thesis_id,
            "instrument_id": instrument_id,
            "account_id": account_id,
            "title": title or "",
            "body_md": body_md or "",
            "notes": notes or "",
            "author": "agent" if str(author).lower() == "agent" else "user",
            "status": "active",
            "opened_date": opened_date or now[:10],
            "closed_date": "",
            "created_at": now,
            "updated_at": now,
        }
        if self._db is None:
            self._mem_theses[thesis_id] = row
        else:
            async with self._lock:
                await self._db.execute(
                    "INSERT INTO investor_theses (thesis_id, instrument_id, "
                    "account_id, title, body_md, notes, author, status, "
                    "opened_date, closed_date, created_at, updated_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    tuple(row[k] for k in (
                        "thesis_id", "instrument_id", "account_id", "title",
                        "body_md", "notes", "author", "status", "opened_date",
                        "closed_date", "created_at", "updated_at",
                    )),
                )
                await self._db.commit()
        await self.add_entry(
            thesis_id=thesis_id, kind="opened", rationale=text,
            entry_date=row["opened_date"], txn_id=txn_id,
            valuation_snapshot=valuation_snapshot,
        )
        return thesis_id

    async def add_entry(
        self,
        *,
        thesis_id: str,
        rationale: str,
        kind: str = "note",
        verdict: str = "",
        entry_date: str = "",
        txn_id: str = "",
        falsifier_id: str = "",
        valuation_snapshot: dict | None = None,
    ) -> str:
        """Append one immutable entry. There is deliberately no counterpart."""
        await self.initialize()
        text = self._require_rationale(rationale)
        if kind not in ENTRY_KINDS:
            raise ThesisValidationError(
                f"unknown entry kind {kind!r}; one of {list(ENTRY_KINDS)}"
            )
        if verdict and verdict not in REVIEW_VERDICTS:
            raise ThesisValidationError(
                f"unknown verdict {verdict!r}; one of {list(REVIEW_VERDICTS)}. "
                f"There is deliberately no 'dismiss' — 'holding anyway' is "
                f"'still_holds' and belongs on the record."
            )
        now = _now_iso()
        entry_id = new_id("te_")
        snapshot = json.dumps(valuation_snapshot or {}, ensure_ascii=False)
        row = {
            "entry_id": entry_id,
            "thesis_id": thesis_id,
            "entry_date": entry_date or now[:10],
            "kind": kind,
            "rationale": text,
            "verdict": verdict,
            "valuation_snapshot": snapshot,
            "txn_id": txn_id,
            "falsifier_id": falsifier_id,
            "created_at": now,
        }
        if self._db is None:
            self._mem_entries[entry_id] = row
            return entry_id
        async with self._lock:
            await self._db.execute(
                "INSERT INTO investor_thesis_entries (entry_id, thesis_id, "
                "entry_date, kind, rationale, verdict, valuation_snapshot, "
                "txn_id, falsifier_id, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                tuple(row[k] for k in (
                    "entry_id", "thesis_id", "entry_date", "kind", "rationale",
                    "verdict", "valuation_snapshot", "txn_id", "falsifier_id",
                    "created_at",
                )),
            )
            await self._db.commit()
        return entry_id

    async def add_falsifier(
        self,
        *,
        thesis_id: str,
        statement: str,
        cadence_days: int = 90,
        author: str = "user",
        metric: str = "",
        comparator: str = "",
        threshold: str = "",
    ) -> str:
        await self.initialize()
        text = (statement or "").strip()
        if not text:
            raise ThesisValidationError(
                "a falsifier needs a statement — 'what would prove me wrong' "
                "cannot be checked if it is not written down"
            )
        now = _now_iso()
        falsifier_id = new_id("fa_")
        row = {
            "falsifier_id": falsifier_id,
            "thesis_id": thesis_id,
            "statement": text,
            "cadence_days": max(1, int(cadence_days or 90)),
            "status": "open",
            "last_checked": "",
            "tripped_at": "",
            "note": "",
            "created_at": now,
            "author": "agent" if str(author).lower() == "agent" else "user",
            # All three or none. A metric with no threshold cannot fire and a
            # threshold with no metric has nothing to read — a half-specified
            # check is one the user believes covers them while it never runs.
            "metric": metric.strip() if (metric and comparator and threshold) else "",
            "comparator": comparator.strip() if (metric and comparator and threshold) else "",
            "threshold": str(threshold).strip() if (metric and comparator and threshold) else "",
        }
        if self._db is None:
            self._mem_falsifiers[falsifier_id] = row
            return falsifier_id
        async with self._lock:
            await self._db.execute(
                "INSERT INTO investor_falsifiers (falsifier_id, thesis_id, "
                "statement, cadence_days, status, last_checked, tripped_at, "
                "note, created_at, author, metric, comparator, threshold) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                tuple(row[k] for k in (
                    "falsifier_id", "thesis_id", "statement", "cadence_days",
                    "status", "last_checked", "tripped_at", "note", "created_at",
                    "author", "metric", "comparator", "threshold",
                )),
            )
            await self._db.commit()
        return falsifier_id

    async def mark_falsifier(
        self,
        *,
        falsifier_id: str,
        status: str,
        rationale: str,
        note: str = "",
        checked_on: str = "",
    ) -> str:
        """Trip / retire / re-check a falsifier, and JOURNAL it.

        The status change and the journal entry are one operation on purpose:
        a falsifier that flipped with no recorded reason tells a later reader
        that something happened and nothing about what.
        """
        await self.initialize()
        if status not in FALSIFIER_STATUSES:
            raise ThesisValidationError(
                f"unknown falsifier status {status!r}; one of "
                f"{list(FALSIFIER_STATUSES)}"
            )
        text = self._require_rationale(rationale)
        now = _now_iso()
        stamp = checked_on or now[:10]
        current = await self.get_falsifier(falsifier_id)
        if current is None:
            raise ThesisValidationError(f"no falsifier {falsifier_id}")
        tripped_at = stamp if status == "tripped" else current.tripped_at

        if self._db is None:
            row = self._mem_falsifiers[falsifier_id]
            row.update(
                status=status, last_checked=stamp, tripped_at=tripped_at, note=note
            )
        else:
            async with self._lock:
                await self._db.execute(
                    "UPDATE investor_falsifiers SET status=?, last_checked=?, "
                    "tripped_at=?, note=? WHERE falsifier_id=?",
                    (status, stamp, tripped_at, note, falsifier_id),
                )
                await self._db.commit()

        return await self.add_entry(
            thesis_id=current.thesis_id,
            kind="falsifier_tripped" if status == "tripped" else "note",
            rationale=text,
            entry_date=stamp,
            falsifier_id=falsifier_id,
        )

    async def revise_body(
        self, *, thesis_id: str, body_md: str, rationale: str, title: str = ""
    ) -> str:
        """Rewrite the CASE, and journal the revision.

        The body is mutable — a thesis genuinely evolves — but every change
        leaves an immutable entry saying why. That split is deliberate: the
        current case should read as one document, while the history of how it
        got there stays unforgeable.
        """
        await self.initialize()
        text = self._require_rationale(rationale)
        now = _now_iso()
        if self._db is None:
            row = self._mem_theses.get(thesis_id)
            if row is None:
                raise ThesisValidationError(f"no thesis {thesis_id}")
            row["body_md"] = body_md
            if title:
                row["title"] = title
            row["updated_at"] = now
        else:
            async with self._lock:
                if title:
                    await self._db.execute(
                        "UPDATE investor_theses SET body_md=?, title=?, updated_at=? "
                        "WHERE thesis_id=?",
                        (body_md, title, now, thesis_id),
                    )
                else:
                    await self._db.execute(
                        "UPDATE investor_theses SET body_md=?, updated_at=? "
                        "WHERE thesis_id=?",
                        (body_md, now, thesis_id),
                    )
                await self._db.commit()
        return await self.add_entry(
            thesis_id=thesis_id, kind="revision", rationale=text
        )

    async def record_review(
        self,
        *,
        thesis_id: str,
        verdict: str,
        rationale: str,
        valuation_snapshot: dict | None = None,
        review_date: str = "",
    ) -> str:
        """One of exactly three exits. "Hold anyway" is `still_holds`.

        A ``falsified`` verdict closes the thesis but does NOT sell anything
        and does not recommend selling — recording that the reason is gone is
        a different act from acting on it, and conflating them would make the
        journal something the user is afraid to be honest in.
        """
        await self.initialize()
        if verdict not in REVIEW_VERDICTS:
            raise ThesisValidationError(
                f"unknown verdict {verdict!r}; one of {list(REVIEW_VERDICTS)}. "
                f"There is deliberately no 'dismiss'."
            )
        text = self._require_rationale(rationale)
        now = _now_iso()
        stamp = review_date or now[:10]
        entry_id = await self.add_entry(
            thesis_id=thesis_id, kind="review", rationale=text, verdict=verdict,
            entry_date=stamp, valuation_snapshot=valuation_snapshot,
        )
        if verdict == "falsified":
            if self._db is None:
                row = self._mem_theses.get(thesis_id)
                if row is not None:
                    row.update(status="falsified", closed_date=stamp, updated_at=now)
            else:
                async with self._lock:
                    await self._db.execute(
                        "UPDATE investor_theses SET status='falsified', "
                        "closed_date=?, updated_at=? WHERE thesis_id=?",
                        (stamp, now, thesis_id),
                    )
                    await self._db.commit()
        # Every open falsifier counts as checked at a review — otherwise the
        # queue re-offers what the user just sat down and considered.
        for falsifier in await self.list_falsifiers(thesis_id=thesis_id):
            if falsifier.status != "open":
                continue
            if self._db is None:
                self._mem_falsifiers[falsifier.falsifier_id]["last_checked"] = stamp
            else:
                async with self._lock:
                    await self._db.execute(
                        "UPDATE investor_falsifiers SET last_checked=? "
                        "WHERE falsifier_id=?",
                        (stamp, falsifier.falsifier_id),
                    )
                    await self._db.commit()
        return entry_id

    async def delete_marked_thesis(self, thesis_id: str, marker: str) -> bool:
        """Delete a thesis AND its journal — only if its body carries ``marker``.

        The one deletion path in this module, and it is deliberately narrow.
        The append-only invariant exists so a journal cannot be revised to match
        the outcome; that argument applies to the USER'S judgements, and it is
        the reason there is no general `delete_thesis` and should never be one.

        Seeded example data is a different thing: it was never the user's
        reasoning, and a vault that ships it must be able to take it back. So
        membership is decided by the marker — not by an id the caller passes,
        not by a date range, not by a guess at which rows look like examples. A
        thesis without the marker is REFUSED even when its id is named, which is
        what keeps this from becoming the general delete by accident.

        The marker is read from ``notes`` OR ``body_md``. It used to live only in
        the body, which meant an internal token rendered in the middle of the
        thesis prose on screen; `notes` is where row provenance belongs. Both are
        accepted so vaults seeded before that change still clean up — dropping
        the body check would strand their example data as undeletable.
        """
        await self.initialize()
        if not marker:
            raise ThesisValidationError(
                "delete_marked_thesis requires a marker — an unmarked delete "
                "would be the general deletion path this module does not have"
            )
        current = await self.get_thesis(thesis_id)
        if current is None:
            return False
        if marker not in (current.notes or "") and marker not in (
            current.body_md or ""
        ):
            raise ThesisValidationError(
                f"thesis {thesis_id} does not carry {marker!r} — refusing to "
                f"delete a thesis that is not marked example data"
            )
        if self._db is None:
            self._mem_theses.pop(thesis_id, None)
            for key in [
                k for k, v in self._mem_falsifiers.items() if v["thesis_id"] == thesis_id
            ]:
                self._mem_falsifiers.pop(key, None)
            for key in [
                k for k, v in self._mem_entries.items() if v["thesis_id"] == thesis_id
            ]:
                self._mem_entries.pop(key, None)
            return True
        async with self._lock:
            for table in (
                "investor_thesis_entries", "investor_falsifiers", "investor_theses",
            ):
                await self._db.execute(
                    f"DELETE FROM {table} WHERE thesis_id = ?", (thesis_id,)
                )
            await self._db.commit()
        return True

    # ── reads ────────────────────────────────────────────────────────────

    async def get_thesis(self, thesis_id: str) -> Thesis | None:
        await self.initialize()
        if self._db is None:
            row = self._mem_theses.get(thesis_id)
            return _thesis_from_row(row) if row else None
        async with self._db_read.execute(  # type: ignore[union-attr]
            "SELECT * FROM investor_theses WHERE thesis_id = ?", (thesis_id,)
        ) as cur:
            row = await cur.fetchone()
        return _thesis_from_row(dict(row)) if row else None

    async def list_theses(
        self, *, instrument_id: str = "", status: str = "", limit: int = 100, offset: int = 0
    ) -> dict:
        """``{items, total, has_more}`` — the total is a real count (Rule 20)."""
        await self.initialize()
        limit = max(1, min(500, int(limit or 100)))
        offset = max(0, int(offset or 0))
        if self._db is None:
            rows = [
                r for r in self._mem_theses.values()
                if (not instrument_id or r["instrument_id"] == instrument_id)
                and (not status or r["status"] == status)
            ]
            rows.sort(key=lambda r: (r.get("opened_date", ""), r["thesis_id"]), reverse=True)
            page = rows[offset : offset + limit]
            return {
                "items": [_thesis_from_row(r) for r in page],
                "total": len(rows),
                "has_more": offset + len(page) < len(rows),
            }
        clauses, params = [], []
        if instrument_id:
            clauses.append("instrument_id = ?")
            params.append(instrument_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT COUNT(*) AS n FROM investor_theses {where}", tuple(params)
        ) as cur:
            total = (await cur.fetchone())["n"]
        async with self._db_read.execute(  # type: ignore[union-attr]
            f"SELECT * FROM investor_theses {where} "
            f"ORDER BY opened_date DESC, thesis_id DESC LIMIT ? OFFSET ?",
            (*params, limit, offset),
        ) as cur:
            rows = [dict(r) for r in await cur.fetchall()]
        return {
            "items": [_thesis_from_row(r) for r in rows],
            "total": int(total),
            "has_more": offset + len(rows) < int(total),
        }

    async def get_falsifier(self, falsifier_id: str) -> Falsifier | None:
        await self.initialize()
        if self._db is None:
            row = self._mem_falsifiers.get(falsifier_id)
            return _falsifier_from_row(row) if row else None
        async with self._db_read.execute(  # type: ignore[union-attr]
            "SELECT * FROM investor_falsifiers WHERE falsifier_id = ?", (falsifier_id,)
        ) as cur:
            row = await cur.fetchone()
        return _falsifier_from_row(dict(row)) if row else None

    async def list_falsifiers(
        self, *, thesis_id: str = "", status: str = ""
    ) -> list[Falsifier]:
        """# arch:bounded-by-domain — a thesis has a handful, by construction."""
        await self.initialize()
        if self._db is None:
            rows = [
                r for r in self._mem_falsifiers.values()
                if (not thesis_id or r["thesis_id"] == thesis_id)
                and (not status or r["status"] == status)
            ]
        else:
            clauses, params = [], []
            if thesis_id:
                clauses.append("thesis_id = ?")
                params.append(thesis_id)
            if status:
                clauses.append("status = ?")
                params.append(status)
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            async with self._db_read.execute(  # type: ignore[union-attr]
                f"SELECT * FROM investor_falsifiers {where} ORDER BY created_at",
                tuple(params),
            ) as cur:
                rows = [dict(r) for r in await cur.fetchall()]
        return [_falsifier_from_row(r) for r in rows]

    async def list_entries(self, *, thesis_id: str = "") -> list[ThesisEntry]:
        """The journal, oldest first.

        # arch:bounded-by-domain — one thesis's full history IS the artefact;
        # a paged decision journal is a different, less useful document.
        """
        await self.initialize()
        if self._db is None:
            rows = [
                r for r in self._mem_entries.values()
                if not thesis_id or r["thesis_id"] == thesis_id
            ]
        else:
            where = "WHERE thesis_id = ?" if thesis_id else ""
            params = (thesis_id,) if thesis_id else ()
            async with self._db_read.execute(  # type: ignore[union-attr]
                f"SELECT * FROM investor_thesis_entries {where} "
                f"ORDER BY entry_date, created_at",
                params,
            ) as cur:
                rows = [dict(r) for r in await cur.fetchall()]
        rows.sort(key=lambda r: (r.get("entry_date", ""), r.get("created_at", "")))
        return [_entry_from_row(r) for r in rows]

    async def attention(self, *, today: str) -> dict:
        """What the journal is waiting on — the queue that keeps it alive.

        Without this the journal is write-only and dies in six weeks: falsifiers
        get written at buy time and never looked at again, which is precisely
        the failure mode the falsifier was invented to prevent.
        """
        await self.initialize()
        tripped: list[dict] = []
        due: list[dict] = []
        for falsifier in await self.list_falsifiers():
            thesis = await self.get_thesis(falsifier.thesis_id)
            if thesis is None or thesis.status != "active":
                continue
            row = {
                "falsifier_id": falsifier.falsifier_id,
                "thesis_id": falsifier.thesis_id,
                "instrument_id": thesis.instrument_id,
                "statement": falsifier.statement,
                "status": falsifier.status,
                "last_checked": falsifier.last_checked,
                "cadence_days": falsifier.cadence_days,
            }
            if falsifier.status == "tripped":
                tripped.append(row)
            elif falsifier.is_due(today):
                due.append(row)
        return {
            "tripped_falsifiers": tripped,
            "reviews_due": due,
            "tripped_count": len(tripped),
            "reviews_due_count": len(due),
        }


def _thesis_from_row(row: dict) -> Thesis:
    return Thesis(
        thesis_id=row["thesis_id"],
        instrument_id=row["instrument_id"],
        title=row.get("title", "") or "",
        body_md=row.get("body_md", "") or "",
        notes=row.get("notes", "") or "",
        account_id=row.get("account_id", "") or "",
        status=row.get("status", "active") or "active",
        opened_date=row.get("opened_date", "") or "",
        closed_date=row.get("closed_date", "") or "",
        created_at=row.get("created_at", "") or "",
        updated_at=row.get("updated_at", "") or "",
        author=row.get("author", "user") or "user",
    )


def _falsifier_from_row(row: dict) -> Falsifier:
    return Falsifier(
        falsifier_id=row["falsifier_id"],
        thesis_id=row["thesis_id"],
        statement=row.get("statement", "") or "",
        cadence_days=int(row.get("cadence_days") or 90),
        status=row.get("status", "open") or "open",
        last_checked=row.get("last_checked", "") or "",
        tripped_at=row.get("tripped_at", "") or "",
        note=row.get("note", "") or "",
        created_at=row.get("created_at", "") or "",
        author=row.get("author", "user") or "user",
        metric=row.get("metric", "") or "",
        comparator=row.get("comparator", "") or "",
        threshold=row.get("threshold", "") or "",
    )


def _entry_from_row(row: dict) -> ThesisEntry:
    raw = row.get("valuation_snapshot") or ""
    try:
        snapshot = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        snapshot = {}
    return ThesisEntry(
        entry_id=row["entry_id"],
        thesis_id=row["thesis_id"],
        entry_date=row.get("entry_date", "") or "",
        kind=row.get("kind", "note") or "note",
        rationale=row.get("rationale", "") or "",
        verdict=row.get("verdict", "") or "",
        valuation_snapshot=snapshot if isinstance(snapshot, dict) else {},
        txn_id=row.get("txn_id", "") or "",
        falsifier_id=row.get("falsifier_id", "") or "",
        created_at=row.get("created_at", "") or "",
    )
