"""FinanceLedger — SQLite-backed transaction store.

SQLite is the queryable index; the markdown files under ``finance/transactions/``
are the source of truth (Rule #1: vault content survives the database). The
service can be reindexed from markdown via ``rebuild_from_markdown()`` (wired
in Phase 1.3) when the SQLite file is corrupted, deleted, or out of sync.

Design parity with [activity/decisions.py](../activity/decisions.py):

- Single ``aiosqlite.Connection`` injected at construction; ``None`` triggers
  the in-memory fallback (used by tests).
- Idempotent ``_SCHEMA`` + ``_MIGRATIONS`` — fresh installs and upgrades both
  hit the same code path.
- Every write inside an ``asyncio.Lock``; reads bypass the lock (SQLite WAL
  handles concurrent reads).
- Never raises on routine I/O — a broken ledger must not break the agent loop.
  Errors are recorded in ``_record_failures`` + last_error fields, surfaced
  via ``health()`` for the dashboard.

Decimal arithmetic uses ``Decimal`` exclusively. Strings cross the wire/DB
boundary; ``Decimal`` is used internally for sum/compare operations. Float is
banned from this module — see ``infra/money.py`` for the shared parsing helpers.

``_normalize_amount`` below is deliberately NOT ``infra.money.fmt``: it is fixed
at 2 dp and returns ``"0.00"`` on a parse failure, which is right for a receipt
total an auditor re-checks at reconcile time and wrong for a share price. New
non-receipt callers use ``infra/money.py``, which takes precision as a parameter
and raises instead of zeroing. The locale heuristic itself is shared — imported
below as ``_resolve_separators`` — so the two cannot drift.
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from dataclasses import asdict, replace
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING

from agntspace.finance.dates import txn_date_problem
from agntspace.finance.project_learning import TrainingRow as ProjectTrainingRow
from agntspace.finance.types import (
    USER_DECIDED_SOURCES as _USER_DECIDED_SOURCES,
)
from agntspace.finance.types import (
    Budget,
    LineItem,
    PaymentStatus,
    TaxLine,
    Transaction,
    TransactionStatus,
    normalize_item_description,
    normalize_merchant_source,
    normalize_spend_kind,
    normalize_txn_type,
)
from agntspace.infra.money import GROUPED as _GROUPED
from agntspace.infra.money import resolve_separators as _resolve_separators

if TYPE_CHECKING:
    import aiosqlite

log = logging.getLogger(__name__)


async def load_verified(ledger: object) -> tuple:
    """Every verified transaction, newest first: the shared revision-cached
    snapshot when the ledger has one, else a plain query (fakes in tests)."""
    snapshot = getattr(ledger, "verified_snapshot", None)
    if snapshot is not None:
        return tuple(await snapshot())
    return tuple(await ledger.list_transactions(status="verified", limit=1_000_000))  # type: ignore[attr-defined]

# Sentinel payment filter: "still owed" = unpaid OR partially paid. Module-level
# so the @staticmethod clause builder and the public `FinanceLedger.UNSETTLED`
# attribute can never drift apart.
_UNSETTLED = "__unsettled__"

# Category filter value meaning "a line with no category". The same label
# the dashboard and the category drill-down show for those lines.
UNCATEGORIZED_FILTER = "(uncategorized)"  # arch:deterministic — filter sentinel, not strategy

# Line-level project provenance this engine wrote itself. Excluded from the
# training read (Rule 27d) — a learner fed its own output makes a wrong
# generalisation STRONGER every time it fires, which is the one failure mode
# that leaves a learning system worse off than no learning at all.
# ``_project_rows_for_txn`` already refused an engine-set HEADER for exactly
# this reason; the line stamps went straight in beside it. Measured when the
# gap was found: 11 verified lines, all of them the engine agreeing with
# itself, and the count grows with every draft approved as-suggested.
_ENGINE_LINE_SOURCES = frozenset({"learned", "merchant_history", "llm"})  # arch:deterministic — provenance vocabulary, not strategy


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _project_rows_for_txn(
    *,
    merchant_slug: str,
    txn_project: str,
    txn_project_source: str,
    items: list[tuple[str, str, str, str]],
    txn_id: str = "",
    decided_at: str = "",
) -> list[ProjectTrainingRow]:
    """One verified transaction's line items, as project-training evidence.

    Pure, and separate from the query, because the interesting rule is not
    the SQL: **a project the user set on the HEADER is a decision about every
    line under it**, and until now the learner never saw it. Training read
    ``li.project_slug`` alone, so a receipt attributed with the header
    dropdown taught nothing — and worse, its lines landed in the density
    gate's denominator as "deliberately left blank", arguing against
    attributing at that merchant at all. Measured on this vault: **106
    verified lines** carried a user-set header project their line items
    never inherited.

    Two guards decide when the header may speak for a blank line, and both
    are load-bearing:

    * **Only a USER-decided header.** An engine-set header (``learned`` /
      ``merchant_history`` / ``llm``) inherited into training would feed the
      learner its own output as if it were evidence — a self-confirming loop
      that makes a wrong generalisation stronger every time it fires. 22 of
      those 132 lines are exactly that, and they stay excluded.
    * **Only a WHOLESALE attribution.** If any line carries its own project,
      the receipt was split by hand and the remaining blanks are deliberate;
      inheriting the header over them would overwrite the user's silence
      with the header's answer.

    Note the two interact, and the direction is deliberate: because engine
    stamps are blanked above BEFORE this check, a receipt whose header the
    user set and whose lines only ever carried the engine's guess now counts
    as wholesale. That is the faithful read — "split by hand" means by HAND,
    and the engine agreeing with itself on a line is not the user splitting
    anything.
    """
    rows = [
        ProjectTrainingRow(
            description=desc,
            merchant_slug=merchant_slug,
            category_slug=category,
            # An ENGINE-authored line stamp is not evidence — it is this
            # learner's own earlier guess, and reading it back is the
            # self-confirming loop Rule 27d forbids. Blanked rather than
            # dropped: the line still exists, so it still belongs in the
            # density denominator, exactly like any untouched blank. It is
            # NOT a deliberate clear (its source is not a user source), so
            # it teaches "no project" no more than it teaches a project.
            project_slug="" if source in _ENGINE_LINE_SOURCES else project,
            project_source="" if source in _ENGINE_LINE_SOURCES else source,
            txn_id=txn_id,
            decided_at=decided_at,
        )
        for desc, category, project, source in items
    ]
    if not txn_project or txn_project_source not in _USER_DECIDED_SOURCES:
        return rows
    if any(row.project_slug for row in rows):
        return rows
    return [
        replace(row, project_slug=txn_project, project_source=txn_project_source)
        for row in rows
    ]


def _normalize_amount(raw: str | int | float | Decimal) -> str:
    """Coerce an amount to a canonical decimal string.

    Accepts the inputs that flow through the ingest pipeline (LLM-extracted
    strings, numeric DB values from legacy data). Always returns a 2-or-more
    decimal-place string. Returns ``"0.00"`` on any parse failure — the auditor
    catches the discrepancy at reconcile time, never silently dropped.

    Locale-robust so European/Swedish receipts survive: space / non-breaking
    space (U+00A0) / thin space (U+202F) thousands separators (``"1 399,80"``),
    comma decimals (``"399,80"``), EU dot-thousands + comma-decimal
    (``"1.399,80"``), and US comma-thousands + dot-decimal (``"1,399.80"``).
    See ``_resolve_separators`` for the grouping heuristic.
    """
    if isinstance(raw, Decimal):
        return f"{raw:.2f}"
    if isinstance(raw, (int, float)):
        return f"{Decimal(str(raw)):.2f}"
    text = str(raw or "0").strip()
    if not text:
        return "0.00"
    # Negative if a leading minus (ASCII '-' or Unicode minus U+2212) or
    # accounting parentheses wrap the value ("(12,50)" → -12.50).
    negative = text.startswith(("-", "−")) or (
        text.startswith("(") and text.endswith(")")
    )
    # Keep only digits and the two separator characters. One pass drops currency
    # symbols/codes ($ € £ kr SEK), ALL whitespace (incl. U+00A0 / U+202F used as
    # thousands separators in sv/fr/de), the sign, and stray letters.
    seps = "".join(ch for ch in text if ch.isdigit() or ch in ".,")
    if not seps:
        return "0.00"
    try:
        # GROUPED: receipts are human/OCR input, where "1.399 kr" means 1399.
        # Passed explicitly because infra/money defaults to STRICT for the
        # machine-formatted input its other callers handle.
        value = Decimal(_resolve_separators(seps, policy=_GROUPED) or "0")
    except InvalidOperation:
        return "0.00"
    return f"{-value if negative else value:.2f}"


def _new_txn_id() -> str:
    """Short, URL-safe transaction ID. uuid4 base32 truncated."""
    return uuid.uuid4().hex[:12]


#: A project filter: one slug, or a tuple of slugs (a parent project and its
#: sub-projects, from ``finance.project_tree.ProjectTree.scope``).
ProjectFilter = str | tuple[str, ...]


def project_filter_slugs(project: ProjectFilter) -> tuple[str, ...]:
    """The slugs a project filter matches; empty when there is no filter."""
    if isinstance(project, str):
        return (project,) if project else ()
    return tuple(slug for slug in project if slug)


class FinanceLedger:
    """SQLite-backed ledger for transactions, line items, budgets, merchants.

    Phase 1 implements the transaction + line_item + merchant tables. Phase 2
    adds the budget + budget_consumed tables (the schema is here from day one
    so the migration is one ``ALTER`` away — but consumption is a no-op until
    the budget service is wired).
    """

    # Base schema. New columns / tables go in ``_MIGRATIONS`` — never edit
    # this string after the first release; it's the v1 baseline that older
    # vaults still have on disk.
    _SCHEMA = """
    CREATE TABLE IF NOT EXISTS finance_transactions (
        txn_id          TEXT PRIMARY KEY,
        txn_date        TEXT    NOT NULL,
        merchant_slug   TEXT    NOT NULL DEFAULT '',
        currency        TEXT    NOT NULL DEFAULT '',
        total           TEXT    NOT NULL DEFAULT '0.00',
        tax             TEXT    NOT NULL DEFAULT '0.00',
        project_slug    TEXT    NOT NULL DEFAULT '',
        status          TEXT    NOT NULL DEFAULT 'verified',
        payment_method  TEXT    NOT NULL DEFAULT '',
        source_file     TEXT    NOT NULL DEFAULT '',
        content_hash    TEXT    NOT NULL DEFAULT '',
        correlation_id  TEXT    NOT NULL DEFAULT '',
        notes           TEXT    NOT NULL DEFAULT '',
        created_at      TEXT    NOT NULL,
        verified_at     TEXT    NOT NULL DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_finance_txn_date     ON finance_transactions(txn_date);
    CREATE INDEX IF NOT EXISTS idx_finance_txn_merchant ON finance_transactions(merchant_slug);
    CREATE INDEX IF NOT EXISTS idx_finance_txn_project  ON finance_transactions(project_slug);
    CREATE INDEX IF NOT EXISTS idx_finance_txn_status   ON finance_transactions(status);
    CREATE INDEX IF NOT EXISTS idx_finance_txn_hash     ON finance_transactions(content_hash);

    CREATE TABLE IF NOT EXISTS finance_line_items (
        item_id         TEXT PRIMARY KEY,
        txn_id          TEXT NOT NULL REFERENCES finance_transactions(txn_id) ON DELETE CASCADE,
        description     TEXT NOT NULL DEFAULT '',
        quantity        TEXT NOT NULL DEFAULT '',
        unit_price      TEXT NOT NULL DEFAULT '',
        amount          TEXT NOT NULL DEFAULT '0.00',
        category_slug   TEXT NOT NULL DEFAULT '',
        project_slug    TEXT NOT NULL DEFAULT '',
        tax_deductible  INTEGER NOT NULL DEFAULT 0,
        notes           TEXT NOT NULL DEFAULT '',
        position        INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS idx_finance_item_txn      ON finance_line_items(txn_id);
    CREATE INDEX IF NOT EXISTS idx_finance_item_category ON finance_line_items(category_slug);
    CREATE INDEX IF NOT EXISTS idx_finance_item_project  ON finance_line_items(project_slug);

    CREATE TABLE IF NOT EXISTS finance_merchants (
        merchant_slug    TEXT PRIMARY KEY,
        canonical_name   TEXT NOT NULL,
        aliases          TEXT NOT NULL DEFAULT '[]',
        country          TEXT NOT NULL DEFAULT '',
        default_category TEXT NOT NULL DEFAULT '',
        notes            TEXT NOT NULL DEFAULT '',
        last_seen        TEXT NOT NULL DEFAULT ''
    );
    """

    # Idempotent migrations. Each statement individually try/excepts at
    # apply time so an "already applied" error doesn't break the boot.
    _MIGRATIONS: list[str] = [  # arch:deterministic — schema migrations, not strategy
        # Phase 2 budget tables — created from day one so Phase 2 just turns
        # them on. Empty rows == no budget = no behavior change.
        """CREATE TABLE IF NOT EXISTS finance_budgets (
            budget_id      TEXT PRIMARY KEY,
            period         TEXT NOT NULL,
            scope_type     TEXT NOT NULL,
            scope_slug     TEXT NOT NULL DEFAULT '',
            category_slug  TEXT NOT NULL DEFAULT '',
            amount         TEXT NOT NULL DEFAULT '0.00',
            currency       TEXT NOT NULL DEFAULT '',
            notes          TEXT NOT NULL DEFAULT '',
            created_at     TEXT NOT NULL,
            updated_at     TEXT NOT NULL DEFAULT ''
        )""",
        "CREATE INDEX IF NOT EXISTS idx_finance_budget_period ON finance_budgets(period)",
        "CREATE INDEX IF NOT EXISTS idx_finance_budget_scope  ON finance_budgets(scope_type, scope_slug)",
        # Idempotent consumption ledger — one row per (budget, txn) pairing.
        # Phase 2 populates this on commit; Phase 1 leaves it empty.
        """CREATE TABLE IF NOT EXISTS finance_budget_consumed (
            budget_id   TEXT NOT NULL REFERENCES finance_budgets(budget_id) ON DELETE CASCADE,
            txn_id      TEXT NOT NULL REFERENCES finance_transactions(txn_id) ON DELETE CASCADE,
            amount      TEXT NOT NULL DEFAULT '0.00',
            currency    TEXT NOT NULL DEFAULT '',
            ts          TEXT NOT NULL,
            PRIMARY KEY (budget_id, txn_id)
        )""",
        # Phase 1.5 accounting fields. Each ALTER is wrapped in a try/except
        # at apply-time so a re-run of an already-migrated DB is a no-op.
        # Pre-1.5 rows default to empty strings, distinguishable from
        # extractions where the field was actually empty (the LLM either
        # populates with content or leaves blank).
        "ALTER TABLE finance_transactions ADD COLUMN receipt_number  TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN document_type   TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN subtotal        TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN vendor_tax_id   TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN vendor_address  TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN due_date        TEXT NOT NULL DEFAULT ''",
        "CREATE INDEX IF NOT EXISTS idx_finance_txn_due_date ON finance_transactions(due_date)",
        # Persistent vendor tax_id on the merchant record so subsequent
        # receipts confirm/correct the merchant identity.
        "ALTER TABLE finance_merchants ADD COLUMN tax_id          TEXT NOT NULL DEFAULT ''",
        "CREATE INDEX IF NOT EXISTS idx_finance_merchant_tax_id ON finance_merchants(tax_id)",
        # Phase 3 — per-merchant default project (custom rule). Set explicitly
        # by the user; SuggestionEngine Layer A applies it to new ingest the
        # same way ``default_category`` already works.
        "ALTER TABLE finance_merchants ADD COLUMN default_project TEXT NOT NULL DEFAULT ''",
        # Phase 1.5 — discounts + tip + item codes. The reconciliation
        # equation is now: sum(items.amount) - discount_total + tax + tip ≈ total.
        # All optional; pre-1.5 rows default to empty (zero) and the
        # reconciliation math treats empty as 0.
        "ALTER TABLE finance_transactions ADD COLUMN discount_total       TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN discount_description TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN tip                  TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_line_items   ADD COLUMN item_code            TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_line_items   ADD COLUMN discount             TEXT NOT NULL DEFAULT ''",
        # Index on item_code for future "what did I buy with this SKU?" queries.
        "CREATE INDEX IF NOT EXISTS idx_finance_item_code ON finance_line_items(item_code)",
        # Phase 1.5 — VAT breakdown. tax_breakdown_json is a JSON-encoded
        # list of {rate, amount, taxable_base} entries; one entry per VAT
        # rate present on the receipt. Empty list "[]" is the default for
        # consumer receipts that print only a single VAT line, OR for
        # reverse-charge invoices (which also flip reverse_charge=1).
        "ALTER TABLE finance_transactions ADD COLUMN tax_breakdown_json   TEXT NOT NULL DEFAULT '[]'",
        "ALTER TABLE finance_transactions ADD COLUMN buyer_tax_id         TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN reverse_charge       INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE finance_line_items   ADD COLUMN tax_rate             TEXT NOT NULL DEFAULT ''",
        # Phase 1.6 — signed cash/öre rounding adjustment (Swedish öresavrundning
        # etc.). Reconciliation: sum(items) - discount + tax + tip + rounding ≈ total.
        "ALTER TABLE finance_transactions ADD COLUMN rounding             TEXT NOT NULL DEFAULT ''",
        # Phase 2 — suggestion provenance. Tracks WHO last set each slug:
        # ""             = unassigned (default; no one set it yet)
        # "merchant_default" = applied from merchant.default_category hint (deterministic)
        # "merchant_history" = applied from prior verified-transaction history (deterministic)
        # "llm"          = LLM categorize/attribution skill assigned it
        # "user"         = user set it manually (no prior agent suggestion)
        # "user_override" = user changed an agent-supplied value (Bayesian feedback signal)
        # Used by the approval flow to compute trust feedback per item; the
        # UI uses it to render the "suggested by …" badge next to each chip.
        "ALTER TABLE finance_line_items   ADD COLUMN category_source      TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_line_items   ADD COLUMN project_source       TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN project_source       TEXT NOT NULL DEFAULT ''",
        # Merchant provenance (2026-08-05). The merchant was the ONLY slug
        # with no provenance, so a matcher's guess and a value read out of
        # the user's own import were stored identically and badged
        # identically — 1,629 rows on this vault. Vocabulary + why
        # "not_in_source" exists: finance/types.py MERCHANT_SOURCES.
        "ALTER TABLE finance_transactions ADD COLUMN merchant_source      TEXT NOT NULL DEFAULT ''",
        # Capital vs operating (2026-08-05). A second axis beside txn_type:
        # a 4.55M property purchase is genuinely `expense` and genuinely not
        # a grocery bill. See finance/types.py SPEND_KINDS.
        "ALTER TABLE finance_transactions ADD COLUMN spend_kind           TEXT NOT NULL DEFAULT ''",
        # Phase 2.1 (2026-07-15) — hand-made marks on a printed row. A receipt
        # is paper and people draw on it; a pen strike is the strongest human
        # signal on the document and says something the print does not (usually
        # "I returned this"). The vision pass records the mark, the user says
        # what it means, and `annotation_resolution` stores their word for it.
        #   annotation            "" = clean print; else the mark seen
        #   annotation_note       verbatim handwriting on/near the row
        #   annotation_resolution "" = UNRESOLVED and blocks approval; else an
        #                         option id from item-annotation-resolve's YAML.
        # Pre-2.1 rows default to "" — no mark was ever looked for on them, and
        # per the owner's 2026-07-15 scope call they are NOT back-filled.
        "ALTER TABLE finance_line_items   ADD COLUMN annotation            TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_line_items   ADD COLUMN annotation_note       TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_line_items   ADD COLUMN annotation_resolution TEXT NOT NULL DEFAULT ''",
        # Unresolved marks are queried across the whole pending set ("what is
        # waiting on me?"), so the partial index keeps that scan off the table.
        "CREATE INDEX IF NOT EXISTS idx_finance_item_annotation "
        "ON finance_line_items(annotation) WHERE annotation != ''",
        # Phase 2 — audit flags column (was draft-only via markdown). Now
        # persisted on the ledger row so the API can surface them to the
        # UI without round-tripping through markdown. JSON-encoded list of
        # short codes ("totals_mismatch", "duplicate_suspected", etc.).
        # Pre-2.0 rows default to "[]" — empty audit, distinguishable from
        # "this draft was processed and had zero issues".
        "ALTER TABLE finance_transactions ADD COLUMN audit_flags_json     TEXT NOT NULL DEFAULT '[]'",
        # Per-merchant extraction hints (user-authored). When set, a
        # resolved-to-this-merchant receipt showing extraction trouble
        # triggers a single re-extraction pass with these hints in the
        # prompt. Empty default == no hints; pre-existing merchants unaffected.
        "ALTER TABLE finance_merchants ADD COLUMN extraction_hints TEXT NOT NULL DEFAULT ''",
        # Phase 2.2 (2026-07-28) — settlement state. A DIFFERENT axis from
        # `status`: that column says whether the RECORD is trustworthy, these
        # say whether the MONEY moved. Every pre-2.2 row defaults to '' =
        # UNKNOWN, which is the honest value — we never asked the user whether
        # those were paid, and defaulting them to 'paid' would assert a fact
        # about their money that nobody established (Rule 16).
        # There is deliberately NO `overdue` column: it is derived from
        # due_date + payment_status at read time, because a stored overdue
        # flag is correct the day it is written and wrong every day after.
        "ALTER TABLE finance_transactions ADD COLUMN payment_status        TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN payment_status_source TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN paid_date             TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN paid_amount           TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN reconciled            INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE finance_transactions ADD COLUMN reconciled_date       TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE finance_transactions ADD COLUMN reimbursable          INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE finance_transactions ADD COLUMN reimbursed            INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE finance_transactions ADD COLUMN tags_json             TEXT NOT NULL DEFAULT '[]'",
        # "What do I still owe?" scans the unpaid set across the whole ledger,
        # so keep that scan off the table. Partial index — the overwhelming
        # majority of rows are UNKNOWN/paid and don't belong in it.
        "CREATE INDEX IF NOT EXISTS idx_finance_txn_payment_status "
        "ON finance_transactions(payment_status) WHERE payment_status != ''",
        "CREATE INDEX IF NOT EXISTS idx_finance_txn_paid_date ON finance_transactions(paid_date)",
        # "Paid but not yet reconciled" is the monthly bank-check query.
        "CREATE INDEX IF NOT EXISTS idx_finance_txn_reconciled "
        "ON finance_transactions(reconciled) WHERE reconciled = 0",
        # ── 2026-08-04 — money-flow direction (expense/income/transfer/
        # loan_payment). Default 'expense' is a FACT, not a guess: the ledger
        # was purchase-only until this axis existed, so every historical row
        # is an expense and every aggregate stays byte-identical.
        "ALTER TABLE finance_transactions ADD COLUMN txn_type TEXT NOT NULL DEFAULT 'expense'",
        # Partial index — spend walks filter to expense; the non-expense set
        # (income/transfer/loan_payment) is what cash-flow queries scan.
        "CREATE INDEX IF NOT EXISTS idx_finance_txn_type "
        "ON finance_transactions(txn_type) WHERE txn_type != 'expense'",
        # The model whose response became the row. Empty on every row
        # written before the column existed. Not back-filled here: a guess
        # from the current pin would name a model that may not have run.
        "ALTER TABLE finance_transactions ADD COLUMN extraction_model TEXT NOT NULL DEFAULT ''",
        # ── 2026-09-01 — duplicate-audit suppressions (Rule 27: "not a
        # duplicate" is a remembered verdict, never re-proposed). Keyed on
        # the group id, which hashes the sorted member txn_ids — a new
        # duplicate joining the group changes the key, so fresh evidence
        # legitimately re-surfaces it.
        "CREATE TABLE IF NOT EXISTS finance_duplicate_suppressions ("
        "  group_key TEXT PRIMARY KEY,"
        "  member_txn_ids TEXT NOT NULL DEFAULT '[]',"
        "  note TEXT NOT NULL DEFAULT '',"
        "  created_at TEXT NOT NULL DEFAULT ''"
        ")",
        # ── 2026-10-29 — intake names. A channel links a photo in chat by
        # the name it arrived under (``telegram-<chat>-<ts>.jpg``); filing
        # renames it to ``library/YYYY-MM/<draft_id><ext>``, and a second
        # copy of a receipt already filed is deleted as a duplicate. One row
        # per intake name says where that file's bytes now live, so the link
        # written at intake still resolves after filing.
        "CREATE TABLE IF NOT EXISTS finance_intake_names ("
        "  intake_name TEXT PRIMARY KEY,"
        "  logical_path TEXT NOT NULL DEFAULT '',"
        "  txn_id TEXT NOT NULL DEFAULT '',"
        "  recorded_at TEXT NOT NULL DEFAULT ''"
        ")",
        # ── 2026-12-11 — duplicate-audit evidence per transaction. Two
        # writers, two column sets: an import states what its source says
        # about a row (source_kind / entered_at / source_record /
        # source_item), and the optical check stores what a receipt image
        # shows (identity_json + the file hash it was read from, and a
        # perceptual fingerprint). Neither changes the transaction row, so
        # no category, project or edit a person made is touched.
        "CREATE TABLE IF NOT EXISTS finance_txn_evidence ("
        "  txn_id TEXT PRIMARY KEY,"
        "  source_kind TEXT NOT NULL DEFAULT '',"
        "  entered_at TEXT NOT NULL DEFAULT '',"
        "  source_record TEXT NOT NULL DEFAULT '',"
        "  source_item TEXT NOT NULL DEFAULT '',"
        "  identity_json TEXT NOT NULL DEFAULT '{}',"
        "  identity_file_hash TEXT NOT NULL DEFAULT '',"
        "  identity_model TEXT NOT NULL DEFAULT '',"
        "  identity_read_at TEXT NOT NULL DEFAULT '',"
        "  image_fingerprint TEXT NOT NULL DEFAULT '',"
        "  updated_at TEXT NOT NULL DEFAULT ''"
        ")",
    ]

    def __init__(
        self,
        db: aiosqlite.Connection | None = None,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._privacy = None
        self._db = db
        # P2.2 wave 2: optional read-replica connection for finance.db read
        # paths (list_transactions, list_pending, get_budget, list_budgets,
        # count_transactions, dashboard aggregations). Falls back to writer
        # when None — preserves legacy single-connection behavior for tests
        # + in-memory fallback mode.
        self._db_read = db_read if db_read is not None else db
        self._lock = asyncio.Lock()
        self._initialized = False

        # The whole verified ledger, loaded once per ledger revision and shared
        # by every aggregate reader in this process (dashboard routes, the
        # finance_summary tool, the # Finances prompt block). Before it, each
        # dashboard visit loaded all verified rows five times over, on the
        # event loop (audit 2026-12-13, finding 3).
        self._snapshot: tuple[object, float, tuple[Transaction, ...]] | None = None
        self._snapshot_lock = asyncio.Lock()

        # In-memory fallback when no DB (test fixtures, degraded mode).
        # Same shape as the SQLite tables — keys are the primary-key columns.
        self._mem_txns: dict[str, dict] = {}
        self._mem_items: dict[str, list[dict]] = {}   # txn_id → [item dict, ...]
        self._mem_merchants: dict[str, dict] = {}
        # Phase 2 budget tables in the in-memory fallback.
        self._mem_budgets: dict[str, dict] = {}
        self._mem_consumed: list[dict] = []   # rows of {budget_id, txn_id, amount, currency, ts}
        self._mem_dup_suppressions: dict[str, dict] = {}   # group_key → row
        self._mem_intake_names: dict[str, dict] = {}   # intake_name → row
        self._mem_txn_evidence: dict[str, dict] = {}   # txn_id → evidence row

        # Health counters (mirrors DecisionLogger.health()).
        self._record_attempts = 0
        self._record_failures = 0
        self._last_error = ""
        self._last_error_ts = ""

    # ────────────────────────────────────────────────────────────────────
    # Lifecycle
    # ────────────────────────────────────────────────────────────────────
    def bind_privacy(self, contract, merchants=None) -> None:
        from agntspace.finance.privacy import FinancePrivacy, ScopedConnection

        if self._privacy is not None:
            self._db, self._db_read = self._privacy.writer, self._privacy.reader
        self._privacy = FinancePrivacy(self, contract)
        if hasattr(contract, "bind_finance_privacy"):
            contract.bind_finance_privacy(self._privacy)
        self._snapshot = None
        if self._db is not None:
            shared = self._db is self._db_read
            self._db = ScopedConnection(self._db, self._privacy)
            self._db_read = self._db if shared else ScopedConnection(self._db_read, self._privacy)
            if merchants is not None:
                merchants.bind_privacy(self._privacy)

    async def refresh_privacy(self) -> None:
        if self._privacy:
            await self._privacy.probe_history()
            if self.privacy_filtered:
                await self._privacy.refresh()

    @property
    def privacy_withheld(self) -> bool:
        return self._privacy is not None and self._privacy.all_private()

    @property
    def privacy_filtered(self) -> bool:
        return self._privacy is not None and self._privacy.mixed

    def _visible(self, records):
        if not self.privacy_filtered:
            return records
        blocked = self._privacy.current().hidden
        return {key: value for key, value in records.items() if key not in blocked}

    async def private_receipt(
        self, source: str, digest: str = "", *, txn_id: str = "", date: str = "",
    ) -> bool:
        if not self._privacy:
            return False
        return await self._privacy.refuses(txn_id, source, digest, date)

    def _require_visible(self) -> None:
        if self.privacy_withheld:
            self._snapshot = None
            raise PermissionError("Finance includes strictly private records")

    async def initialize(self) -> None:
        """Create tables. Safe to call multiple times."""
        if self._initialized:
            return
        if self._db is None:
            self._initialized = True
            return
        async with self._lock:
            try:
                await self._db.executescript(self._SCHEMA)
                for stmt in self._MIGRATIONS:
                    try:
                        await self._db.execute(stmt)
                    except Exception:  # pragma: no cover — migration already applied
                        pass
                await self._db.commit()
                self._initialized = True
            except Exception as exc:
                self._last_error = f"init: {type(exc).__name__}: {exc}"
                self._last_error_ts = _now_iso()
                log.exception("Failed to initialize finance schema")

    # ────────────────────────────────────────────────────────────────────
    # Transactions — write
    # ────────────────────────────────────────────────────────────────────
    async def commit_transaction(self, txn: Transaction) -> str:
        """Write a verified transaction. Returns the txn_id (generated if blank).

        Idempotent on ``content_hash`` when set: a duplicate ``content_hash``
        returns the existing ``txn_id`` without writing. This is the
        belt-and-braces for the receipt ingest pipeline, which already
        short-circuits on hash but might race with manual API calls.

        Raises:
            sqlite3.OperationalError: When the SQLite write hits a lock
                contention that exceeds ``busy_timeout``. Caller MUST handle
                this so the failure is visible (activity event, retry,
                reconcile pass). Pre-2026-04-29 this method swallowed
                exceptions and returned ``""``, which produced silent orphan
                drafts: markdown files on disk but no ledger row, with no
                signal anywhere. Caught the BAUHAUS receipt class then.
            Exception: Any other unexpected failure is re-raised after
                bookkeeping so callers can choose how to handle it.
        """
        self._require_visible()
        self._record_attempts += 1
        if not self._initialized:
            await self.initialize()

        txn_id = txn.txn_id or _new_txn_id()
        created_at = txn.created_at or _now_iso()
        verified_at = (
            txn.verified_at
            if txn.verified_at
            else (created_at if txn.status == TransactionStatus.VERIFIED else "")
        )
        normalized = Transaction(
            txn_id=txn_id,
            txn_date=txn.txn_date,
            merchant_slug=txn.merchant_slug,
            currency=(txn.currency or "").upper(),
            total=_normalize_amount(txn.total),
            tax=_normalize_amount(txn.tax),
            project_slug=txn.project_slug,
            status=txn.status,
            items=tuple(
                LineItem(
                    item_id=item.item_id or uuid.uuid4().hex[:12],
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    amount=_normalize_amount(item.amount),
                    category_slug=item.category_slug,
                    project_slug=item.project_slug,
                    tax_deductible=item.tax_deductible,
                    notes=item.notes,
                    item_code=item.item_code,
                    discount=item.discount,
                    tax_rate=item.tax_rate,
                    category_source=item.category_source,
                    project_source=item.project_source,
                    annotation=item.annotation,
                    annotation_note=item.annotation_note,
                    annotation_resolution=item.annotation_resolution,
                )
                for item in (txn.items or ())
            ),
            payment_method=txn.payment_method,
            source_file=txn.source_file,
            content_hash=txn.content_hash,
            correlation_id=txn.correlation_id,
            notes=txn.notes,
            created_at=created_at,
            verified_at=verified_at,
            # Phase 1.5 — accounting fields must round-trip through the
            # normaliser so commit → fetch preserves everything.
            receipt_number=txn.receipt_number,
            document_type=txn.document_type,
            subtotal=txn.subtotal,
            vendor_tax_id=txn.vendor_tax_id,
            vendor_address=txn.vendor_address,
            due_date=txn.due_date,
            discount_total=txn.discount_total,
            discount_description=txn.discount_description,
            tip=txn.tip,
            # Was silently dropped by this field-by-field rebuild from Phase
            # 1.6 until 2026-08-04 — the exact trap the comment below
            # describes, found while adding txn_type.
            rounding=txn.rounding,
            tax_breakdown=txn.tax_breakdown,
            buyer_tax_id=txn.buyer_tax_id,
            reverse_charge=txn.reverse_charge,
            project_source=txn.project_source,
            merchant_source=txn.merchant_source,
            spend_kind=normalize_spend_kind(txn.spend_kind),
            audit_flags=txn.audit_flags,
            # Phase 2.2 — settlement state. This constructor rebuilds the
            # dataclass FIELD BY FIELD, so anything omitted here is silently
            # replaced by its default and lost on commit — no error, no
            # warning, and a POST response built from the caller's own object
            # still shows the value the user sent. (That is exactly how this
            # was missed once: the workflow test asserted on the response
            # instead of re-reading the row.) Adding a field to Transaction
            # means adding it HERE too.
            payment_status=txn.payment_status,
            payment_status_source=txn.payment_status_source,
            paid_date=txn.paid_date,
            paid_amount=txn.paid_amount,
            reconciled=txn.reconciled,
            reconciled_date=txn.reconciled_date,
            reimbursable=txn.reimbursable,
            reimbursed=txn.reimbursed,
            tags=txn.tags,
            txn_type=normalize_txn_type(txn.txn_type),
            extraction_model=txn.extraction_model,
        )

        if self._privacy and await self._privacy.refuses(
            normalized.txn_id, normalized.source_file, normalized.content_hash, normalized.txn_date
        ):
            raise PermissionError("Strictly private transaction")
        if self._db is None:
            return self._commit_in_memory(normalized)

        try:
            async with self._lock:
                # Hash-based dedup
                if normalized.content_hash:
                    cur = await self._db.execute(
                        "SELECT txn_id FROM finance_transactions "
                        "WHERE content_hash = ? AND status != 'archived' LIMIT 1",
                        (normalized.content_hash,),
                    )
                    row = await cur.fetchone()
                    await cur.close()
                    if row:
                        return row[0]

                await self._db.execute(
                    "INSERT INTO finance_transactions ("
                    "txn_id, txn_date, merchant_slug, currency, total, tax, "
                    "project_slug, status, payment_method, source_file, "
                    "content_hash, correlation_id, notes, created_at, verified_at, "
                    "receipt_number, document_type, subtotal, "
                    "vendor_tax_id, vendor_address, due_date, "
                    "discount_total, discount_description, tip, rounding, "
                    "tax_breakdown_json, buyer_tax_id, reverse_charge, "
                    "project_source, merchant_source, spend_kind, audit_flags_json, "
                    "payment_status, payment_status_source, paid_date, paid_amount, "
                    "reconciled, reconciled_date, reimbursable, reimbursed, tags_json, "
                    "txn_type, extraction_model"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
                    "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        normalized.txn_id,
                        normalized.txn_date,
                        normalized.merchant_slug,
                        normalized.currency,
                        normalized.total,
                        normalized.tax,
                        normalized.project_slug,
                        normalized.status.value,
                        normalized.payment_method,
                        normalized.source_file,
                        normalized.content_hash,
                        normalized.correlation_id,
                        normalized.notes,
                        normalized.created_at,
                        normalized.verified_at,
                        normalized.receipt_number,
                        normalized.document_type,
                        normalized.subtotal,
                        normalized.vendor_tax_id,
                        normalized.vendor_address,
                        normalized.due_date,
                        normalized.discount_total,
                        normalized.discount_description,
                        normalized.tip,
                        normalized.rounding,
                        json.dumps([asdict(tl) for tl in normalized.tax_breakdown], ensure_ascii=False),
                        normalized.buyer_tax_id,
                        1 if normalized.reverse_charge else 0,
                        normalized.project_source,
                        normalized.merchant_source,
                        normalized.spend_kind,
                        json.dumps(list(normalized.audit_flags), ensure_ascii=False),
                        normalized.payment_status.value,
                        normalized.payment_status_source,
                        normalized.paid_date,
                        normalized.paid_amount,
                        1 if normalized.reconciled else 0,
                        normalized.reconciled_date,
                        1 if normalized.reimbursable else 0,
                        1 if normalized.reimbursed else 0,
                        json.dumps(list(normalized.tags), ensure_ascii=False),
                        normalize_txn_type(normalized.txn_type),
                        normalized.extraction_model,
                    ),
                )
                for position, item in enumerate(normalized.items):
                    await self._db.execute(
                        "INSERT INTO finance_line_items ("
                        "item_id, txn_id, description, quantity, unit_price, "
                        "amount, category_slug, project_slug, tax_deductible, "
                        "notes, position, item_code, discount, tax_rate, "
                        "category_source, project_source, "
                        "annotation, annotation_note, annotation_resolution"
                        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            item.item_id,
                            normalized.txn_id,
                            item.description,
                            item.quantity,
                            item.unit_price,
                            item.amount,
                            item.category_slug,
                            item.project_slug,
                            1 if item.tax_deductible else 0,
                            item.notes,
                            position,
                            item.item_code,
                            item.discount,
                            item.tax_rate,
                            item.category_source,
                            item.project_source,
                            item.annotation,
                            item.annotation_note,
                            item.annotation_resolution,
                        ),
                    )
                await self._db.commit()
            return normalized.txn_id
        except Exception as exc:
            self._record_failures += 1
            self._last_error = f"commit: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to commit transaction %s", txn_id)
            # 2026-04-29: re-raise so callers (ingest pipeline, reconcile,
            # admin endpoint) can surface the failure instead of treating
            # an empty-string return as success. The pre-2026-04-29 swallow
            # produced 8 orphan drafts on the user's vault when SQLite lock
            # contention exceeded busy_timeout — markdown files on disk,
            # no ledger row, NO failure event in /api/activity. The
            # `_record_failures` counter and `_last_error*` are still
            # populated above so health-check endpoints continue to surface
            # aggregate failure rates.
            raise

    def _commit_in_memory(self, txn: Transaction) -> str:
        """Test-mode write — same idempotency contract as the SQLite path."""
        if txn.content_hash:
            for existing in self._visible(self._mem_txns).values():
                if (
                    existing.get("content_hash") == txn.content_hash
                    and existing.get("status") != "archived"
                ):
                    return existing["txn_id"]
        self._mem_txns[txn.txn_id] = {
            "txn_id": txn.txn_id,
            "txn_date": txn.txn_date,
            "merchant_slug": txn.merchant_slug,
            "currency": txn.currency,
            "total": txn.total,
            "tax": txn.tax,
            "project_slug": txn.project_slug,
            "status": txn.status.value,
            "payment_method": txn.payment_method,
            "source_file": txn.source_file,
            "content_hash": txn.content_hash,
            "correlation_id": txn.correlation_id,
            "notes": txn.notes,
            "created_at": txn.created_at,
            "verified_at": txn.verified_at,
            # Phase 1.5 accounting fields
            "receipt_number": txn.receipt_number,
            "document_type": txn.document_type,
            "subtotal": txn.subtotal,
            "vendor_tax_id": txn.vendor_tax_id,
            "vendor_address": txn.vendor_address,
            "due_date": txn.due_date,
            "discount_total": txn.discount_total,
            "discount_description": txn.discount_description,
            "tip": txn.tip,
            "rounding": txn.rounding,
            # VAT
            "tax_breakdown_json": json.dumps(
                [asdict(tl) for tl in txn.tax_breakdown], ensure_ascii=False,
            ),
            "buyer_tax_id": txn.buyer_tax_id,
            "reverse_charge": 1 if txn.reverse_charge else 0,
            # Phase 2 — suggestion provenance
            "project_source": txn.project_source,
            "merchant_source": txn.merchant_source,
            "spend_kind": txn.spend_kind,
            "audit_flags_json": json.dumps(list(txn.audit_flags), ensure_ascii=False),
            # Phase 2.2 — settlement state
            "payment_status": txn.payment_status.value,
            "payment_status_source": txn.payment_status_source,
            "paid_date": txn.paid_date,
            "paid_amount": txn.paid_amount,
            "reconciled": 1 if txn.reconciled else 0,
            "reconciled_date": txn.reconciled_date,
            "reimbursable": 1 if txn.reimbursable else 0,
            "reimbursed": 1 if txn.reimbursed else 0,
            "tags_json": json.dumps(list(txn.tags), ensure_ascii=False),
            # Money-flow direction (2026-08-04)
            "txn_type": normalize_txn_type(txn.txn_type),
            "extraction_model": txn.extraction_model,
        }
        self._mem_items[txn.txn_id] = [
            {**asdict(item), "position": i, "tax_deductible": int(item.tax_deductible)}
            for i, item in enumerate(txn.items)
        ]
        return txn.txn_id

    async def replace_draft_extraction(self, txn: Transaction) -> bool:
        """Overwrite a DRAFT row's extraction-derived fields + line items in place.

        The user-triggered re-extract flow: re-read the SAME receipt file and
        replace the draft's line items + totals + audit flags WITHOUT changing
        the ``txn_id``, ``created_at``, ``content_hash``, ``correlation_id`` or
        ``source_file`` (those are preserved by omission from the UPDATE).

        Refuses any row that is NOT currently a ``draft`` (verified/archived
        must be reopened first) and returns ``False`` — the caller surfaces
        that as a 409. Returns ``True`` on a successful in-place replace,
        ``False`` when the row is missing or not a draft.

        Raises on a SQLite write failure (same re-raise contract as
        ``commit_transaction``) so lock contention is visible, never a silent
        no-op.
        """
        self._require_visible()
        if await self.private_receipt(txn.source_file, txn.content_hash, txn_id=txn.txn_id):
            return False
        if not self._initialized:
            await self.initialize()
        txn_id = txn.txn_id
        if not txn_id:
            return False

        norm_items = tuple(
            LineItem(
                item_id=item.item_id or uuid.uuid4().hex[:12],
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=_normalize_amount(item.amount),
                category_slug=item.category_slug,
                project_slug=item.project_slug,
                tax_deductible=item.tax_deductible,
                notes=item.notes,
                item_code=item.item_code,
                discount=item.discount,
                tax_rate=item.tax_rate,
                category_source=item.category_source,
                project_source=item.project_source,
                annotation=item.annotation,
                annotation_note=item.annotation_note,
                annotation_resolution=item.annotation_resolution,
            )
            for item in (txn.items or ())
        )
        total = _normalize_amount(txn.total)
        tax = _normalize_amount(txn.tax)
        currency = (txn.currency or "").upper()
        tax_breakdown_json = json.dumps(
            [asdict(tl) for tl in txn.tax_breakdown], ensure_ascii=False,
        )
        audit_flags_json = json.dumps(list(txn.audit_flags), ensure_ascii=False)

        if self._db is None:
            existing = self._visible(self._mem_txns).get(txn_id)
            if existing is None or existing.get("status") != "draft":
                return False
            existing.update({
                "txn_date": txn.txn_date,
                "merchant_slug": txn.merchant_slug,
                "currency": currency,
                "total": total,
                "tax": tax,
                "project_slug": txn.project_slug,
                "payment_method": txn.payment_method,
                "notes": txn.notes,
                "receipt_number": txn.receipt_number,
                "document_type": txn.document_type,
                "subtotal": txn.subtotal,
                "vendor_tax_id": txn.vendor_tax_id,
                "vendor_address": txn.vendor_address,
                "due_date": txn.due_date,
                "discount_total": txn.discount_total,
                "discount_description": txn.discount_description,
                "tip": txn.tip,
                "rounding": txn.rounding,
                "tax_breakdown_json": tax_breakdown_json,
                "buyer_tax_id": txn.buyer_tax_id,
                "reverse_charge": 1 if txn.reverse_charge else 0,
                "project_source": txn.project_source,
                "merchant_source": txn.merchant_source,
                "spend_kind": txn.spend_kind,
                "audit_flags_json": audit_flags_json,
                "extraction_model": txn.extraction_model,
            })
            self._mem_items[txn_id] = [
                {**asdict(item), "position": i, "tax_deductible": int(item.tax_deductible)}
                for i, item in enumerate(norm_items)
            ]
            return True

        self._record_attempts += 1
        try:
            async with self._lock:
                cur = await self._db.execute(
                    "SELECT status FROM finance_transactions WHERE txn_id = ?",
                    (txn_id,),
                )
                row = await cur.fetchone()
                await cur.close()
                if row is None or row[0] != "draft":
                    return False
                await self._db.execute(
                    "DELETE FROM finance_line_items WHERE txn_id = ?", (txn_id,),
                )
                await self._db.execute(
                    "UPDATE finance_transactions SET "
                    "txn_date=?, merchant_slug=?, currency=?, total=?, tax=?, "
                    "project_slug=?, payment_method=?, notes=?, "
                    "receipt_number=?, document_type=?, subtotal=?, "
                    "vendor_tax_id=?, vendor_address=?, due_date=?, "
                    "discount_total=?, discount_description=?, tip=?, rounding=?, "
                    "tax_breakdown_json=?, buyer_tax_id=?, reverse_charge=?, "
                    "project_source=?, merchant_source=?, spend_kind=?, audit_flags_json=?, "
                    "extraction_model=? "
                    "WHERE txn_id=? AND status='draft'",
                    (
                        txn.txn_date, txn.merchant_slug, currency, total, tax,
                        txn.project_slug, txn.payment_method, txn.notes,
                        txn.receipt_number, txn.document_type, txn.subtotal,
                        txn.vendor_tax_id, txn.vendor_address, txn.due_date,
                        txn.discount_total, txn.discount_description, txn.tip,
                        txn.rounding,
                        tax_breakdown_json, txn.buyer_tax_id,
                        1 if txn.reverse_charge else 0,
                        txn.project_source, txn.merchant_source, txn.spend_kind,
                        audit_flags_json, txn.extraction_model, txn_id,
                    ),
                )
                for position, item in enumerate(norm_items):
                    await self._db.execute(
                        "INSERT INTO finance_line_items ("
                        "item_id, txn_id, description, quantity, unit_price, "
                        "amount, category_slug, project_slug, tax_deductible, "
                        "notes, position, item_code, discount, tax_rate, "
                        "category_source, project_source, "
                        "annotation, annotation_note, annotation_resolution"
                        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            item.item_id, txn_id, item.description, item.quantity,
                            item.unit_price, item.amount, item.category_slug,
                            item.project_slug, 1 if item.tax_deductible else 0,
                            item.notes, position, item.item_code, item.discount,
                            item.tax_rate, item.category_source, item.project_source,
                            item.annotation, item.annotation_note,
                            item.annotation_resolution,
                        ),
                    )
                await self._db.commit()
            return True
        except Exception as exc:
            self._record_failures += 1
            self._last_error = f"replace_draft: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to replace draft extraction %s", txn_id)
            raise

    # ────────────────────────────────────────────────────────────────────
    # Transactions — read
    # ────────────────────────────────────────────────────────────────────
    async def get_transaction(self, txn_id: str) -> Transaction | None:
        """Fetch one transaction with its line items, or None if not found."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return None
            items = self._visible(self._mem_items).get(txn_id, [])
            return self._row_to_transaction(row, items)
        try:
            # P2.2: pure SELECT — read-replica path.
            cur = await self._db_read.execute(
                "SELECT * FROM finance_transactions WHERE txn_id = ?",
                (txn_id,),
            )
            cur.row_factory = _dict_row_factory
            row = await cur.fetchone()
            await cur.close()
            if row is None:
                return None
            items_cur = await self._db_read.execute(
                "SELECT * FROM finance_line_items WHERE txn_id = ? ORDER BY position",
                (txn_id,),
            )
            items_cur.row_factory = _dict_row_factory
            item_rows = await items_cur.fetchall()
            await items_cur.close()
            return self._row_to_transaction(row, item_rows)
        except Exception as exc:
            self._last_error = f"get: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to fetch transaction %s", txn_id)
            return None

    async def count_transactions(
        self,
        *,
        since: str = "",
        until: str = "",
        merchant_slug: str = "",
        project_slug: ProjectFilter = "",
        category_slug: str = "",
        status: str = "",
        currency: str = "",
        search: str = "",
        payment_status: str = "",
        overdue_before: str = "",
        txn_type: str = "",
    ) -> int:
        """True total count for the same filter as ``list_transactions``,
        independent of the limit/offset slicing. Powers the Rule 20 shape
        ``{transactions, total, has_more}`` on the ledger UI so the count
        card never lies about how many records exist for a filter.

        Returns 0 on database error (matches list_transactions's
        defensive behavior — never raises into the route layer).
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        clauses, params = self._build_filter_clauses(
            since=since, until=until, merchant_slug=merchant_slug,
            project_slug=project_slug, category_slug=category_slug,
            status=status, currency=currency, search=search,
            payment_status=payment_status, overdue_before=overdue_before,
            txn_type=txn_type,
        )

        if self._db is None:
            return len(self._list_in_memory(
                since, until, merchant_slug, project_slug,
                category_slug, status, currency, search,
                10**9, 0,  # effectively unbounded for count purposes
                payment_status=payment_status, overdue_before=overdue_before,
                txn_type=txn_type,
            ))

        where = " AND ".join(clauses) if clauses else "1=1"
        sql = f"SELECT COUNT(*) FROM finance_transactions t WHERE {where}"
        try:
            # P2.2: pure SELECT — read-replica path.
            cur = await self._db_read.execute(sql, tuple(params))
            row = await cur.fetchone()
            await cur.close()
            return int(row[0]) if row else 0
        except Exception as exc:
            self._last_error = f"count: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to count transactions")
            return 0

    async def coverage(self, *, status: str = "verified") -> dict:
        """All-time coverage of the ledger: oldest + newest ``txn_date`` and a
        true count, computed DB-side via ``MIN/MAX/COUNT``.

        This is deliberately NOT ``min(t.txn_date for t in list_transactions())``:
        ``list_transactions`` caps at a ``limit`` and returns newest-first, so a
        capped list's ``min()`` would silently drop the true oldest record and
        report a wrong "records since" date — the exact Rule-20 (numbers-never-
        lie) failure that let the agent claim spending started "April 2026" when
        the ledger reaches back to 2016. ``MIN/MAX/COUNT`` are O(1) with the
        ``idx_finance_txn_date`` / ``idx_finance_txn_status`` indexes.

        ``status`` filters to one lifecycle state (default ``"verified"``); the
        empty string means "all-visible" (excludes archived + rejected), matching
        ``list_transactions``. Returns
        ``{"oldest": "YYYY-MM-DD"|"", "newest": "YYYY-MM-DD"|"", "count": int}``.
        Never raises — returns zeros on error.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        clauses, params = self._build_filter_clauses(
            since="", until="", merchant_slug="", project_slug="",
            category_slug="", status=status, currency="", search="",
        )

        if self._db is None:
            rows = self._list_in_memory(
                "", "", "", "", "", status, "", "", 10**9, 0,
            )

            def _d(r: object) -> str:
                if isinstance(r, dict):
                    return str(r.get("txn_date") or "")
                return str(getattr(r, "txn_date", "") or "")

            dates = [d for d in (_d(r) for r in rows) if d]
            return {
                "oldest": min(dates) if dates else "",
                "newest": max(dates) if dates else "",
                "count": len(rows),
            }

        where = " AND ".join(clauses) if clauses else "1=1"
        # NULLIF(txn_date,'') so blank/undated rows (common after bulk imports)
        # don't become the "oldest" — an empty string sorts before any real date
        # in SQLite, which would report an empty "records since". COUNT(*) still
        # counts every verified row, dated or not, so the count stays whole.
        sql = (
            "SELECT MIN(NULLIF(txn_date,'')), MAX(NULLIF(txn_date,'')), COUNT(*) "
            f"FROM finance_transactions t WHERE {where}"
        )
        try:
            # Pure SELECT — read-replica path.
            cur = await self._db_read.execute(sql, tuple(params))
            row = await cur.fetchone()
            await cur.close()
            if not row:
                return {"oldest": "", "newest": "", "count": 0}
            return {
                "oldest": row[0] or "",
                "newest": row[1] or "",
                "count": int(row[2] or 0),
            }
        except Exception as exc:
            self._last_error = f"coverage: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to compute finance coverage")
            return {"oldest": "", "newest": "", "count": 0}

    @staticmethod
    def _build_filter_clauses(
        *,
        since: str,
        until: str,
        merchant_slug: str,
        project_slug: ProjectFilter,
        category_slug: str,
        status: str,
        currency: str,
        search: str,
        payment_status: str = "",
        overdue_before: str = "",
        txn_type: str = "",
    ) -> tuple[list[str], list]:
        """Pure helper — builds the WHERE clauses + params shared by
        ``list_transactions`` and ``count_transactions``. Keeps the two
        in lockstep so a future filter change never lands on one side
        without the other.

        ``payment_status`` filters settlement state; the sentinel
        ``"unsettled"`` means "unpaid OR partially paid" — the shape of the
        question people actually ask ("what's outstanding?"), which no single
        stored value expresses.

        ``overdue_before`` (a YYYY-MM-DD date, normally today) additionally
        requires a due date strictly before it. Overdue is DERIVED here rather
        than stored for the same reason it is derived everywhere else: a stored
        flag is right the day it is written and wrong every day after, and the
        caller passing the date in is what keeps it testable.
        """
        clauses: list[str] = []
        params: list = []

        if status:
            clauses.append("t.status = ?")
            params.append(status)
        else:
            clauses.append("t.status NOT IN ('archived', 'rejected')")
        if txn_type:
            clauses.append("t.txn_type = ?")
            params.append(txn_type)
        if since:
            clauses.append("t.txn_date >= ?")
            params.append(since)
        if until:
            clauses.append("t.txn_date <= ?")
            params.append(until)
        if merchant_slug:
            clauses.append("t.merchant_slug = ?")
            params.append(merchant_slug)
        # Line-item filters are uncorrelated IN-subqueries, not correlated
        # EXISTS: SQLite answered the EXISTS form by walking the item index
        # once per transaction (1.17 s to count one project on a 6,075-row
        # ledger) and the IN form with one index probe (0.013 s).
        # A parent project's filter is a tuple of slugs (it and its sub-projects).
        project_slugs = project_filter_slugs(project_slug)
        if project_slugs:
            marks = ",".join("?" * len(project_slugs))
            clauses.append(f"(t.project_slug IN ({marks}) OR t.txn_id IN ("
                           "SELECT i.txn_id FROM finance_line_items i "
                           f"WHERE i.project_slug IN ({marks})))")
            params.extend(project_slugs)
            params.extend(project_slugs)
        if category_slug == UNCATEGORIZED_FILTER:
            # The sentinel the category drill-down uses for lines with no
            # category; it is never a stored slug.
            clauses.append("t.txn_id IN (SELECT i.txn_id FROM finance_line_items i "
                           "WHERE COALESCE(i.category_slug, '') = '')")
        elif category_slug:
            clauses.append("t.txn_id IN (SELECT i.txn_id FROM finance_line_items i "
                           "WHERE i.category_slug = ?)")
            params.append(category_slug)
        if currency:
            clauses.append("t.currency = ?")
            params.append(currency.upper())
        if search and search.strip():
            needle = f"%{search.strip()}%"
            clauses.append(
                "(t.txn_id LIKE ? OR t.merchant_slug LIKE ? OR EXISTS ("
                "SELECT 1 FROM finance_line_items i "
                "WHERE i.txn_id = t.txn_id AND i.description LIKE ?))"
            )
            params.append(needle)
            params.append(needle)
            params.append(needle)
        if payment_status:
            if payment_status == _UNSETTLED:
                # "What's outstanding" is not one stored value — it is unpaid
                # OR partially paid. UNKNOWN is deliberately excluded: we never
                # asked about those, and sweeping them in would present rows
                # nobody said were owed as if they were (Rule 16).
                clauses.append("t.payment_status IN (?, ?)")
                params.append(PaymentStatus.UNPAID.value)
                params.append(PaymentStatus.PARTIALLY_PAID.value)
            else:
                clauses.append("t.payment_status = ?")
                params.append(payment_status)
        if overdue_before:
            clauses.append("(t.due_date != '' AND t.due_date < ?)")
            params.append(overdue_before)
        return clauses, params

    # Sentinel project filter meaning "line items with NO effective project"
    # (own project empty AND parent transaction project empty). The API
    # can't express that via ?project_slug= (empty = "no filter"), so the
    # dashboard Items view passes this sentinel.
    UNATTRIBUTED = "__none__"

    # Sentinel payment filter meaning "still owed" = unpaid OR partially paid.
    # The question people ask is "what's outstanding?", which no single stored
    # value answers; an empty filter already means "no filter", so the union
    # needs its own name. Deliberately EXCLUDES unknown-payment-state rows —
    # see the clause comment.
    UNSETTLED = _UNSETTLED

    @staticmethod
    def _build_item_filter_clauses(
        *,
        since: str,
        until: str,
        merchant_slug: str,
        project_slug: ProjectFilter,
        category_slug: str,
        status: str,
        currency: str,
        search: str,
    ) -> tuple[list[str], list]:
        """WHERE clauses + params for the flattened line-item join
        (``finance_line_items li JOIN finance_transactions t``). Shared by
        ``list_line_items`` and ``count_line_items`` so they stay in lockstep.

        Project filtering matches the line item's EFFECTIVE project — its own
        ``project_slug`` if set, else the parent transaction's. The
        ``UNATTRIBUTED`` sentinel matches items with no effective project at all.
        """
        clauses: list[str] = []
        params: list = []

        if status:
            clauses.append("t.status = ?")
            params.append(status)
        else:
            clauses.append("t.status NOT IN ('archived', 'rejected')")
        if since:
            clauses.append("t.txn_date >= ?")
            params.append(since)
        if until:
            clauses.append("t.txn_date <= ?")
            params.append(until)
        if merchant_slug:
            clauses.append("t.merchant_slug = ?")
            params.append(merchant_slug)
        if project_slug == FinanceLedger.UNATTRIBUTED:
            clauses.append("(li.project_slug = '' AND t.project_slug = '')")
        elif project_slugs := project_filter_slugs(project_slug):
            marks = ",".join("?" * len(project_slugs))
            clauses.append(
                f"(li.project_slug IN ({marks}) OR (li.project_slug = '' AND t.project_slug IN ({marks})))"
            )
            params.extend(project_slugs)
            params.extend(project_slugs)
        if category_slug:
            clauses.append("li.category_slug = ?")
            params.append(category_slug)
        if currency:
            clauses.append("t.currency = ?")
            params.append(currency.upper())
        if search and search.strip():
            needle = f"%{search.strip()}%"
            clauses.append("(li.description LIKE ? OR t.merchant_slug LIKE ?)")
            params.append(needle)
            params.append(needle)
        return clauses, params

    @staticmethod
    def _flatten_item_row(li: dict, txn: dict) -> dict:
        """Project one (line item, transaction) pair to the flat shape the
        dashboard Items list consumes. ``effective_project_slug`` = the
        line item's own project else the transaction's (split-receipt aware)."""
        line_project = li.get("project_slug", "") or ""
        txn_project = txn.get("project_slug", "") or ""
        return {
            "item_id": li.get("item_id", ""),
            "txn_id": li.get("txn_id", "") or txn.get("txn_id", ""),
            "description": li.get("description", "") or "",
            "quantity": li.get("quantity", "") or "",
            "unit_price": li.get("unit_price", "") or "",
            "amount": li.get("amount", "0.00") or "0.00",
            "category_slug": li.get("category_slug", "") or "",
            "project_slug": line_project,
            "category_source": li.get("category_source", "") or "",
            "project_source": li.get("project_source", "") or "",
            "tax_deductible": bool(li.get("tax_deductible", 0)),
            "notes": li.get("notes", "") or "",
            "item_code": li.get("item_code", "") or "",
            # Hand-made mark on the row + the user's ruling on it. Exposed here
            # so the agent can answer "what's waiting on me?" without a second
            # query path (Rule 25).
            "annotation": li.get("annotation", "") or "",
            "annotation_note": li.get("annotation_note", "") or "",
            "annotation_resolution": li.get("annotation_resolution", "") or "",
            # Transaction context
            "txn_date": txn.get("txn_date", "") or "",
            # "" when the date is usable, else a reason slug. Carried so a
            # renderer cannot quietly repair one: an LLM handed a bare
            # `0002-07-04` printed it as `2025-07-04` — a plausible year that
            # was nowhere in the data — and the row looked ordinary in a table
            # of 26. A value that arrives WITH its verdict has to be shown or
            # deliberately dropped; a bare one invites the smoothing.
            # Both write paths now refuse these, so this is the net under
            # anything already stored or arriving from a path not yet found.
            "date_problem": txn_date_problem(txn.get("txn_date", "") or ""),
            "merchant_slug": txn.get("merchant_slug", "") or "",
            "currency": txn.get("currency", "") or "",
            "status": txn.get("status", "") or "",
            "txn_project_slug": txn_project,
            "effective_project_slug": line_project or txn_project,
            # Money-flow type + merchant provenance. Carried so a caller can
            # tell a row that is MISSING a merchant from one that never had a
            # seller to begin with (salary, a mortgage instalment) or whose
            # blank is a settled answer — without a second query per row.
            "txn_type": normalize_txn_type(txn.get("txn_type")),
            "merchant_source": normalize_merchant_source(txn.get("merchant_source")),
        }

    async def count_pending_review(self) -> dict:
        """Counts for the "what's waiting on the user" surface (Rule 25).

        Returns::

            {"pending_drafts": int,       # receipts awaiting approval (draft)
             "annotated_items": int,      # hand-marked line items with NO
                                          #   resolution — these BLOCK approval
             "annotated_receipts": int}   # distinct drafts carrying such an item

        The annotation counts are the stronger "you must decide something"
        signal: a struck/marked row cannot be approved until the user resolves
        it (``annotation_resolution`` empty). All-time, DB-side COUNT — never a
        sliced-list length (Rule 20). Feeds the shared spend summary so the
        ``finance_summary`` tool, the ``# Finances`` prompt block, and
        ``GET /api/finance/summary`` all agree. Never raises.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        pending_drafts = await self.count_transactions(status="draft")

        if self._db is None:
            drafts = self._list_in_memory(
                "", "", "", "", "", "draft", "", "", 10**9, 0,
            )
            items = 0
            receipts = 0
            for t in drafts:
                hit = False
                for it in (getattr(t, "items", None) or ()):
                    if getattr(it, "annotation", "") and not getattr(
                        it, "annotation_resolution", "",
                    ):
                        items += 1
                        hit = True
                if hit:
                    receipts += 1
            return {
                "pending_drafts": pending_drafts,
                "annotated_items": items,
                "annotated_receipts": receipts,
            }

        # An unresolved annotation only lives on a draft (resolution blocks
        # approval), but the status join makes that explicit + robust to an
        # imported row that skipped the approval flow. Uses idx_finance_item_
        # annotation (WHERE annotation != '').
        sql = (
            "SELECT COUNT(*), COUNT(DISTINCT li.txn_id) "
            "FROM finance_line_items li "
            "JOIN finance_transactions t ON li.txn_id = t.txn_id "
            "WHERE li.annotation != '' AND li.annotation_resolution = '' "
            "AND t.status = 'draft'"
        )
        try:
            cur = await self._db_read.execute(sql)
            row = await cur.fetchone()
            await cur.close()
            items = int(row[0] or 0) if row else 0
            receipts = int(row[1] or 0) if row else 0
        except Exception as exc:
            self._last_error = f"count_pending_review: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to count pending review")
            items = receipts = 0
        return {
            "pending_drafts": pending_drafts,
            "annotated_items": items,
            "annotated_receipts": receipts,
        }

    async def oldest_pending_draft_age_days(self) -> int | None:
        """Age in whole days of the OLDEST pending draft, or None when none.

        H3 (2026-07-20): the aging signal for the morning briefing's
        pending-reviews section and the ``reviews_aging`` outreach nag —
        "8 receipts, oldest 22 days" is actionable where a bare count rots
        quietly. DB-side MIN(created_at) over status='draft' (Rule 20 —
        never derived from a sliced list). Never raises.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        oldest_iso: str | None = None
        if self._db is None:
            drafts = self._list_in_memory(
                "", "", "", "", "", "draft", "", "", 10**9, 0,
            )
            dates = [getattr(t, "created_at", "") for t in drafts]
            dates = [d for d in dates if d]
            oldest_iso = min(dates) if dates else None
        else:
            try:
                cur = await self._db_read.execute(
                    "SELECT MIN(created_at) FROM finance_transactions "
                    "WHERE status = 'draft'"
                )
                row = await cur.fetchone()
                await cur.close()
                oldest_iso = row[0] if row and row[0] else None
            except Exception as exc:
                self._last_error = (
                    f"oldest_pending_draft_age_days: {type(exc).__name__}: {exc}"
                )
                self._last_error_ts = _now_iso()
                log.exception("Failed to read oldest pending draft age")
                return None
        if not oldest_iso:
            return None
        try:
            from datetime import UTC, datetime
            dt = datetime.fromisoformat(str(oldest_iso).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            return max(0, int((datetime.now(UTC) - dt).total_seconds() // 86400))
        except (ValueError, TypeError):
            return None

    async def list_line_items(
        self,
        *,
        since: str = "",
        until: str = "",
        merchant_slug: str = "",
        project_slug: ProjectFilter = "",
        category_slug: str = "",
        status: str = "",
        currency: str = "",
        search: str = "",
        limit: int = 500,
        offset: int = 0,
    ) -> list[dict]:
        """Flattened line items with their transaction context, newest-first.

        One row per LINE ITEM (the actual things bought), not per receipt.
        Project filtering matches the line item's effective project (own else
        parent transaction). Powers the dashboard Items list. Returns plain
        dicts (the join shape doesn't map cleanly to a single dataclass).
        Never raises into the route — returns [] on database error.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        clauses, params = self._build_item_filter_clauses(
            since=since, until=until, merchant_slug=merchant_slug,
            project_slug=project_slug, category_slug=category_slug,
            status=status, currency=currency, search=search,
        )

        if self._db is None:
            return self._list_items_in_memory(
                since, until, merchant_slug, project_slug,
                category_slug, status, currency, search, limit, offset,
            )

        where = " AND ".join(clauses) if clauses else "1=1"
        sql = (
            "SELECT li.*, "
            "t.txn_date AS t_txn_date, t.merchant_slug AS t_merchant_slug, "
            "t.currency AS t_currency, t.status AS t_status, "
            "t.project_slug AS t_project_slug, t.created_at AS t_created_at, "
            "t.txn_type AS t_txn_type, t.merchant_source AS t_merchant_source "
            "FROM finance_line_items li "
            "JOIN finance_transactions t ON li.txn_id = t.txn_id "
            f"WHERE {where} "
            "ORDER BY t.txn_date DESC, t.created_at DESC, li.position ASC "
            "LIMIT ? OFFSET ?"
        )
        params.extend([limit, offset])
        try:
            # P2.2: pure SELECT — read-replica path.
            cur = await self._db_read.execute(sql, tuple(params))
            cur.row_factory = _dict_row_factory
            rows = await cur.fetchall()
            await cur.close()
            out: list[dict] = []
            for r in rows:
                txn = {
                    "txn_id": r.get("txn_id", ""),
                    "txn_date": r.get("t_txn_date", ""),
                    "merchant_slug": r.get("t_merchant_slug", ""),
                    "currency": r.get("t_currency", ""),
                    "status": r.get("t_status", ""),
                    "project_slug": r.get("t_project_slug", ""),
                    "txn_type": r.get("t_txn_type", ""),
                    "merchant_source": r.get("t_merchant_source", ""),
                }
                out.append(self._flatten_item_row(r, txn))
            return out
        except Exception as exc:
            self._last_error = f"list_items: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to list line items")
            return []

    async def line_item_amounts(
        self, *, since: str = "", until: str = "", merchant_slug: str = "",
        project_slug: ProjectFilter = "", category_slug: str = "", status: str = "",
        currency: str = "", search: str = "",
    ) -> dict[str, str]:
        """Exact amounts per currency over ALL matching items, before pagination.

        Reuses the item-list filter semantics, including effective project and
        negative discount lines. Read errors propagate rather than looking like
        a genuine zero spend. Decimal keeps monetary sums out of SQLite floats.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        filters = dict(since=since, until=until, merchant_slug=merchant_slug,
                       project_slug=project_slug, category_slug=category_slug,
                       status=status, currency=currency, search=search)
        totals: dict[str, Decimal] = {}

        def add(currency: str, amount: str) -> None:
            code = (currency or "").upper() or "?"
            value = Decimal(_normalize_amount(amount))
            totals[code] = totals.get(code, Decimal("0")) + value

        if self._db is None:
            rows = await self.list_line_items(**filters, limit=10**9)
            for row in rows:
                add(row["currency"], row["amount"])
        else:
            clauses, params = self._build_item_filter_clauses(**filters)
            where = " AND ".join(clauses) if clauses else "1=1"
            cur = await self._db_read.execute(
                "SELECT t.currency, li.amount FROM finance_line_items li "
                "JOIN finance_transactions t ON t.txn_id = li.txn_id "
                f"WHERE {where}", tuple(params),
            )
            try:
                async for currency, amount in cur:
                    add(currency, amount)
            finally:
                await cur.close()
        return {code: f"{amount:.2f}" for code, amount in sorted(totals.items())}

    async def project_header_divergence(self, project_slug: str) -> list[dict]:
        """Receipts FILED to ``project_slug`` whose line items sit elsewhere.

        A receipt can name one project in its header while its lines name
        others — that is a deliberate, supported state (a hardware run split
        across two boats), and line-level attribution correctly wins. The
        consequence is not obvious: such a receipt contributes FEWER rows to
        the project than it holds, and a receipt whose every line was moved
        contributes NOTHING while still being filed under the project.

        Measured, and the reason this exists: a 1,502.13 SEK Erlandsons receipt
        filed to ``boalife-felicia`` had all six lines moved to
        ``boatlife-scampi``. Asked what was bought for the first project, the
        answer listed 26 items and never mentioned the receipt — correct, and
        indistinguishable from the receipt having been forgotten. The user's
        question was "why is the list not complete?"

        One row per diverging receipt::

            {txn_id, txn_date, merchant_slug, total, currency,
             items_total, items_here, elsewhere: {slug: count}}

        ``items_here == 0`` is the invisible case worth naming first. Ordered
        newest-first. Never raises into a caller — [] on database error.
        """
        self._require_visible()
        target = (project_slug or "").strip()
        if not target or target == self.UNATTRIBUTED:
            return []
        if not self._initialized:
            await self.initialize()

        by_txn: dict[str, dict] = {}

        def _fold(txn: dict, items: list[dict]) -> None:
            elsewhere: dict[str, int] = {}
            here = 0
            for li in items:
                own = (li.get("project_slug") or "").strip()
                if not own or own == target:
                    here += 1
                else:
                    elsewhere[own] = elsewhere.get(own, 0) + 1
            if not elsewhere:
                return
            by_txn[txn.get("txn_id", "")] = {
                "txn_id": txn.get("txn_id", ""),
                "txn_date": txn.get("txn_date", "") or "",
                "merchant_slug": txn.get("merchant_slug", "") or "",
                "total": txn.get("total", "") or "",
                "currency": txn.get("currency", "") or "",
                "items_total": here + sum(elsewhere.values()),
                "items_here": here,
                "elsewhere": dict(sorted(elsewhere.items())),
            }

        if self._db is None:
            for txn_id, items in self._visible(self._mem_items).items():
                txn = self._visible(self._mem_txns).get(txn_id)
                if txn is None:
                    continue
                if (txn.get("project_slug") or "") != target:
                    continue
                if txn.get("status", "") in ("archived", "rejected"):
                    continue
                _fold({**txn, "txn_id": txn_id}, list(items))
        else:
            sql = (
                "SELECT t.txn_id, t.txn_date, t.merchant_slug, t.total, t.currency, "
                "li.project_slug AS li_project "
                "FROM finance_transactions t "
                "JOIN finance_line_items li ON li.txn_id = t.txn_id "
                "WHERE t.project_slug = ? "
                "AND t.status NOT IN ('archived', 'rejected') "
                "ORDER BY t.txn_date DESC, li.position ASC"
            )
            try:
                cur = await self._db_read.execute(sql, (target,))
                cur.row_factory = _dict_row_factory
                rows = await cur.fetchall()
                await cur.close()
            except Exception as exc:
                self._last_error = f"project_divergence: {type(exc).__name__}: {exc}"
                self._last_error_ts = _now_iso()
                log.exception("Failed to compute project header divergence")
                return []
            grouped: dict[str, tuple[dict, list[dict]]] = {}
            for r in rows:
                tid = r.get("txn_id", "")
                if tid not in grouped:
                    grouped[tid] = (r, [])
                grouped[tid][1].append({"project_slug": r.get("li_project", "")})
            for txn, items in grouped.values():
                _fold(txn, items)

        return sorted(
            by_txn.values(), key=lambda d: (d["txn_date"], d["txn_id"]), reverse=True,
        )

    async def count_line_items(
        self,
        *,
        since: str = "",
        until: str = "",
        merchant_slug: str = "",
        project_slug: ProjectFilter = "",
        category_slug: str = "",
        status: str = "",
        currency: str = "",
        search: str = "",
    ) -> int:
        """True total for the same filter as ``list_line_items`` (Rule 20).
        Returns 0 on database error."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        clauses, params = self._build_item_filter_clauses(
            since=since, until=until, merchant_slug=merchant_slug,
            project_slug=project_slug, category_slug=category_slug,
            status=status, currency=currency, search=search,
        )

        if self._db is None:
            return len(self._list_items_in_memory(
                since, until, merchant_slug, project_slug,
                category_slug, status, currency, search, 10**9, 0,
            ))

        where = " AND ".join(clauses) if clauses else "1=1"
        sql = (
            "SELECT COUNT(*) FROM finance_line_items li "
            "JOIN finance_transactions t ON li.txn_id = t.txn_id "
            f"WHERE {where}"
        )
        try:
            cur = await self._db_read.execute(sql, tuple(params))
            row = await cur.fetchone()
            await cur.close()
            return int(row[0]) if row else 0
        except Exception as exc:
            self._last_error = f"count_items: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to count line items")
            return 0

    def _list_items_in_memory(
        self,
        since: str,
        until: str,
        merchant_slug: str,
        project_slug: ProjectFilter,
        category_slug: str,
        status: str,
        currency: str,
        search: str,
        limit: int,
        offset: int,
    ) -> list[dict]:
        """In-memory equivalent of ``list_line_items`` (test / no-DB mode)."""
        needle = search.strip().lower() if search and search.strip() else ""
        cur_upper = currency.upper() if currency else ""
        flat: list[tuple[str, str, dict]] = []  # (txn_date, created_at, row)
        for txn_id, items in self._visible(self._mem_items).items():
            txn = self._visible(self._mem_txns).get(txn_id)
            if txn is None:
                continue
            t_status = txn.get("status", "")
            if status:
                if t_status != status:
                    continue
            elif t_status in ("archived", "rejected"):
                continue
            t_date = txn.get("txn_date", "")
            if since and t_date < since:
                continue
            if until and t_date > until:
                continue
            if merchant_slug and txn.get("merchant_slug", "") != merchant_slug:
                continue
            if cur_upper and (txn.get("currency", "") or "").upper() != cur_upper:
                continue
            t_project = txn.get("project_slug", "") or ""
            for li in items:
                li_project = li.get("project_slug", "") or ""
                effective = li_project or t_project
                if project_slug == self.UNATTRIBUTED:
                    if effective:
                        continue
                elif project_slug and effective not in project_filter_slugs(project_slug):
                    continue
                if category_slug and li.get("category_slug", "") != category_slug:
                    continue
                if needle:
                    desc = (li.get("description", "") or "").lower()
                    merch = (txn.get("merchant_slug", "") or "").lower()
                    if needle not in desc and needle not in merch:
                        continue
                flat.append((t_date, txn.get("created_at", ""), self._flatten_item_row(li, txn)))
        # newest-first by (txn_date, created_at)
        flat.sort(key=lambda x: (x[0], x[1]), reverse=True)
        sliced = flat[offset:offset + limit] if limit < 10**9 else flat[offset:]
        return [row for _, _, row in sliced]

    async def list_transactions(
        self,
        *,
        since: str = "",
        until: str = "",
        merchant_slug: str = "",
        project_slug: ProjectFilter = "",
        category_slug: str = "",
        status: str = "",
        currency: str = "",
        search: str = "",
        payment_status: str = "",
        overdue_before: str = "",
        txn_type: str = "",
        limit: int = 100,
        offset: int = 0,
    ) -> list[Transaction]:
        """Filtered ledger query, newest-first.

        Status defaults to "all visible" — returns ``draft``/``verified``/
        ``superseded`` but excludes ``archived`` and ``rejected``. Pass
        ``status="archived"`` etc. explicitly to include them.

        ``search`` matches a substring (case-insensitive) against the
        transaction ID, merchant slug, or any line item description on the
        transaction. Lets the unified ledger UI offer a single search box
        covering the receipt identity, merchant, and what was purchased.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        clauses, params = self._build_filter_clauses(
            since=since, until=until, merchant_slug=merchant_slug,
            project_slug=project_slug, category_slug=category_slug,
            status=status, currency=currency, search=search,
            payment_status=payment_status, overdue_before=overdue_before,
            txn_type=txn_type,
        )

        if self._db is None:
            return self._list_in_memory(
                since, until, merchant_slug, project_slug,
                category_slug, status, currency, search,
                limit, offset,
                payment_status=payment_status, overdue_before=overdue_before,
                txn_type=txn_type,
            )

        where = " AND ".join(clauses) if clauses else "1=1"
        sql = (
            f"SELECT * FROM finance_transactions t "
            f"WHERE {where} "
            f"ORDER BY t.txn_date DESC, t.created_at DESC "
            f"LIMIT ? OFFSET ?"
        )
        params.extend([limit, offset])

        try:
            # P2.2: pure SELECT — read-replica path for both the txn list AND
            # the line_items lookup. Dashboard polls hit this often.
            cur = await self._db_read.execute(sql, tuple(params))
            cur.row_factory = _dict_row_factory
            rows = await cur.fetchall()
            await cur.close()
            # Line items in BATCHES, never one SELECT per transaction
            # (2026-08-16). The per-row loop this replaces was an N+1 that
            # every dashboard endpoint paid in full: 5,629 verified rows →
            # ~5.6k round-trips through the aiosqlite worker thread PER CALL
            # (~1.2–1.7 s each), and five such calls fired together by the
            # dashboard queued on that one thread — measured 8.8 s wall for
            # the burst vs ~1.5 s for any one of them alone. That is what the
            # owner experienced as "the dashboard is lagging very much".
            items_by_txn = await self._load_items_batched([r["txn_id"] for r in rows])
            return [
                self._row_to_transaction(row, items_by_txn.get(row["txn_id"], []))
                for row in rows
            ]
        except Exception as exc:
            self._last_error = f"list: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to list transactions")
            return []

    # SQLite's default SQLITE_MAX_VARIABLE_NUMBER is 999 on older builds
    # (32766 on 3.32+); 500 keeps every build safe with room for the ORDER BY.
    _ITEMS_BATCH = 500

    async def _load_items_batched(self, txn_ids: list[str]) -> dict[str, list[dict]]:
        """All line items for ``txn_ids`` in ⌈N/500⌉ queries, grouped per
        transaction and ordered by ``position`` — the batched replacement for
        the per-transaction SELECT that made every full-ledger read O(N)
        round-trips. Read-replica path; never raises past the caller's guard."""
        out: dict[str, list[dict]] = {}
        if not txn_ids:
            return out
        for start in range(0, len(txn_ids), self._ITEMS_BATCH):
            chunk = txn_ids[start:start + self._ITEMS_BATCH]
            placeholders = ",".join("?" * len(chunk))
            cur = await self._db_read.execute(
                "SELECT * FROM finance_line_items "  # noqa: S608 — placeholders only, no user text
                f"WHERE txn_id IN ({placeholders}) ORDER BY txn_id, position",
                tuple(chunk),
            )
            cur.row_factory = _dict_row_factory
            for item in await cur.fetchall():
                out.setdefault(item["txn_id"], []).append(item)
            await cur.close()
        return out

    def _list_in_memory(
        self,
        since: str,
        until: str,
        merchant_slug: str,
        project_slug: ProjectFilter,
        category_slug: str,
        status: str,
        currency: str,
        search: str,
        limit: int,
        offset: int,
        payment_status: str = "",
        overdue_before: str = "",
        txn_type: str = "",
    ) -> list[Transaction]:
        """In-memory equivalent of list_transactions for tests.

        The settlement filters are implemented HERE as well as in SQL on
        purpose: most unit tests run against this path, so a filter that only
        existed in SQL would return unfiltered rows in every test and the
        suite would agree with itself while the feature was broken.
        """
        rows = list(self._visible(self._mem_txns).values())
        visible_items = self._visible(self._mem_items)
        projects = project_filter_slugs(project_slug)
        needle = (search or "").strip().lower()

        def keep(r: dict) -> bool:
            if status:
                if r["status"] != status:
                    return False
            elif r["status"] in ("archived", "rejected"):
                return False
            if txn_type and normalize_txn_type(r.get("txn_type")) != txn_type:
                return False
            if since and r["txn_date"] < since:
                return False
            if until and r["txn_date"] > until:
                return False
            if merchant_slug and r["merchant_slug"] != merchant_slug:
                return False
            if currency and r["currency"] != currency.upper():
                return False
            items = visible_items.get(r["txn_id"], [])
            if projects and r["project_slug"] not in projects and not any(
                item.get("project_slug") in projects for item in items
            ):
                return False
            if category_slug:
                wanted = "" if category_slug == UNCATEGORIZED_FILTER else category_slug
                if not any((item.get("category_slug") or "") == wanted for item in items):
                    return False
            if needle:
                txn_id_match = needle in (r.get("txn_id", "") or "").lower()
                merchant_match = needle in (r.get("merchant_slug", "") or "").lower()
                desc_match = False
                for item in items:
                    if needle in (item.get("description", "") or "").lower():
                        desc_match = True
                        break
                if not (txn_id_match or merchant_match or desc_match):
                    return False
            if payment_status:
                current = r.get("payment_status", "") or ""
                if payment_status == _UNSETTLED:
                    # Unpaid OR partially paid — never UNKNOWN (see the SQL
                    # clause: we never asked about those).
                    if current not in (
                        PaymentStatus.UNPAID.value,
                        PaymentStatus.PARTIALLY_PAID.value,
                    ):
                        return False
                elif current != payment_status:
                    return False
            if overdue_before:
                due = r.get("due_date", "") or ""
                if not due or due >= overdue_before:
                    return False
            return True

        filtered = [r for r in rows if keep(r)]
        filtered.sort(
            key=lambda r: (r["txn_date"], r["created_at"]),
            reverse=True,
        )
        page = filtered[offset : offset + limit]
        return [
            self._row_to_transaction(row, visible_items.get(row["txn_id"], []))
            for row in page
        ]

    # ────────────────────────────────────────────────────────────────────
    # Transactions — update / delete
    # ────────────────────────────────────────────────────────────────────
    async def update_transaction_status(
        self,
        txn_id: str,
        status: TransactionStatus,
        *,
        verified_at: str = "",
    ) -> bool:
        """Flip a transaction's status. Used for verify, reject, archive, supersede."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        ts = verified_at or (_now_iso() if status == TransactionStatus.VERIFIED else "")
        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            row["status"] = status.value
            if ts:
                row["verified_at"] = ts
            return True
        try:
            async with self._lock:
                cur = await self._db.execute(
                    "UPDATE finance_transactions SET status = ?, verified_at = ? "
                    "WHERE txn_id = ?",
                    (status.value, ts, txn_id),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"update_status: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to update transaction %s status", txn_id)
            return False

    async def assign_project_to_items(
        self, item_ids: list[str], project_slug: str,
    ) -> dict:
        """One project decision applied to N INDIVIDUAL line items.

        The line-level counterpart to the per-receipt bulk flow, and the gap it
        fills is specific: a receipt with two lines on a project and one left
        blank is not "unattributed" as a RECEIPT, so the per-receipt sweep skips
        it entirely — while the blank line stays invisible to every project view
        forever. Measured on the live vault: 4,476 line items with no project.

        ``project_slug=""`` CLEARS, and that is a real answer rather than an
        absence (Rule 27c): a line the user deliberately marked as belonging to
        no project must be distinguishable from one nobody has looked at, or the
        suggestion comes back forever.

        Provenance is decided per item, because the two cases are different
        evidence (Rule 27a): filling a blank stamps ``user`` — nobody had an
        opinion; changing an existing value stamps ``user_override`` — the
        previous answer was WRONG, which is what the project learner weighs
        most heavily. Deciding this in the caller is how one surface ends up
        recording a correction as a fill, so it is decided here, once.

        Returns true counts (Rule 20), plus the receipts that actually
        changed so the caller can re-materialize exactly those markdown
        mirrors and no others (Rule 1)::

            {assigned, cleared, unchanged, missing, corrections, txn_ids}

        ``unchanged`` are items already on the target — not written, not
        counted as assigned, and NOT in ``txn_ids``, so the number the user is
        shown is the number of rows that actually moved.
        """
        self._require_visible()
        target = (project_slug or "").strip()
        ids = [i.strip() for i in item_ids if i and i.strip()]
        out: dict = {"assigned": 0, "cleared": 0, "unchanged": 0,
                     "missing": 0, "corrections": 0, "txn_ids": []}
        if not ids:
            return out

        current = await self._current_item_projects(ids)
        touched: list[str] = []
        for item_id in ids:
            if item_id not in current:
                out["missing"] += 1
                continue
            now, txn_id = current[item_id]
            now = (now or "").strip()
            if now == target:
                out["unchanged"] += 1
                continue
            source = "user_override" if now else "user"
            if not await self.update_line_item(
                item_id, project_slug=target, project_source=source,
            ):
                out["missing"] += 1
                continue
            if source == "user_override":
                out["corrections"] += 1
            if target:
                out["assigned"] += 1
            else:
                out["cleared"] += 1
            if txn_id and txn_id not in touched:
                touched.append(txn_id)
        out["txn_ids"] = touched
        return out

    async def _current_item_projects(
        self, item_ids: list[str],
    ) -> dict[str, tuple[str, str]]:
        """``{item_id: (own project_slug, txn_id)}`` for ids that EXIST.

        Absence from the result means the row is gone — distinct from a row
        whose project is empty, which is the whole point of the lookup. The
        parent ``txn_id`` rides along so the caller can re-materialize the
        markdown mirror of exactly the receipts that changed, without a second
        query per item.
        """
        found: dict[str, tuple[str, str]] = {}
        if self._db is None:
            wanted = set(item_ids)
            for txn_id, items in self._visible(self._mem_items).items():
                for item in items:
                    iid = item.get("item_id", "")
                    if iid in wanted:
                        found[iid] = (item.get("project_slug", "") or "", txn_id)
            return found
        # Chunked: SQLite's parameter limit is finite and a sweep can pass
        # thousands of ids.
        for start in range(0, len(item_ids), 500):
            chunk = item_ids[start:start + 500]
            marks = ",".join("?" * len(chunk))
            try:
                cur = await self._db_read.execute(
                    f"SELECT item_id, project_slug, txn_id FROM finance_line_items "  # noqa: S608 — placeholders only
                    f"WHERE item_id IN ({marks})",
                    tuple(chunk),
                )
                rows = await cur.fetchall()
                await cur.close()
            except Exception as exc:
                self._last_error = f"item_projects: {type(exc).__name__}: {exc}"
                self._last_error_ts = _now_iso()
                log.exception("Failed to read line-item projects")
                return found
            for r in rows:
                found[r[0]] = (r[1] or "", r[2] or "")
        return found

    async def cache_revision(self) -> tuple[int, int] | None:
        """Cheap cache token for local writes and commits from sibling roles.

        SQLite data_version changes for other connections; total_changes covers
        this connection's writes. Neither alone covers both cases. In-memory
        ledgers return None so readers bypass caches instead of retaining stale
        data. Conservatively invalidates on other writes in a shared database.
        """
        self._require_visible()
        if self.privacy_filtered:
            # No cached totals, revision tokens or verified rows from an older scope.
            self._snapshot = None
            return None
        if self._db is None:
            return None
        async with self._db.execute("PRAGMA data_version") as cursor:
            row = await cursor.fetchone()
        if self._db_read is None or self._db_read is self._db:
            return int(row[0]), self._db.total_changes
        # With a separate read connection, its data_version moves on every
        # COMMIT by any other connection, this ledger's writer included.
        # total_changes alone moves at statement time, before the commit, so
        # a reader that cached under it could keep a pre-commit view; adding
        # the reader's data_version means the commit itself changes the token.
        async with self._db_read.execute("PRAGMA data_version") as cursor:
            read_row = await cursor.fetchone()
        return int(row[0]), self._db.total_changes, int(read_row[0])

    # A ceiling on how long a snapshot may be reused even when the revision
    # has not moved: a write rolled back on the single-connection path leaves
    # total_changes advanced and the token unchanged.
    _SNAPSHOT_MAX_AGE = 300.0  # arch:deterministic — cache safety ceiling, not strategy

    async def verified_snapshot(self) -> tuple[Transaction, ...]:
        """Every verified transaction, in ``list_transactions`` order (newest
        first), loaded at most once per ledger revision.

        Shared by every reader that walks the whole verified ledger, so a
        dashboard visit costs one load, and a visit with no ledger write since
        the last one costs none. The rows are frozen dataclasses, safe to
        share. In-memory ledgers (no revision) load fresh every time. A failed
        load returns ``()`` and is not cached.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        revision = await self.cache_revision()
        if revision is None:
            return tuple(await self.list_transactions(status="verified", limit=10**9))
        loop = asyncio.get_running_loop()
        cached = self._snapshot
        if cached is not None and cached[0] == revision and loop.time() - cached[1] < self._SNAPSHOT_MAX_AGE:
            return cached[2]
        async with self._snapshot_lock:
            revision = await self.cache_revision()
            cached = self._snapshot
            if cached is not None and cached[0] == revision and loop.time() - cached[1] < self._SNAPSHOT_MAX_AGE:
                return cached[2]
            txns = await self._load_verified_off_loop()
            if txns is not None:
                self._snapshot = (revision, loop.time(), txns)
            return txns or ()

    async def _load_verified_off_loop(self) -> tuple[Transaction, ...] | None:
        """The ``list_transactions(status="verified")`` query without a limit,
        with the object building moved off the event loop. The queries already
        run on aiosqlite's thread; building ~13k frozen dataclasses was the
        larger share of the cost and ran on the loop. None on failure."""
        clauses, params = self._build_filter_clauses(
            since="", until="", merchant_slug="", project_slug="",
            category_slug="", status="verified", currency="", search="",
        )
        sql = (
            f"SELECT * FROM finance_transactions t "  # noqa: S608 — fixed clauses, params bound
            f"WHERE {' AND '.join(clauses)} "
            f"ORDER BY t.txn_date DESC, t.created_at DESC"
        )
        try:
            cur = await self._db_read.execute(sql, tuple(params))
            cur.row_factory = _dict_row_factory
            rows = await cur.fetchall()
            await cur.close()
            items_by_txn = await self._load_items_batched([r["txn_id"] for r in rows])
        except Exception as exc:
            self._last_error = f"snapshot: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to load the verified ledger")
            return None

        def _build() -> tuple[Transaction, ...]:
            return tuple(
                self._row_to_transaction(row, items_by_txn.get(row["txn_id"], []))
                for row in rows
            )

        return await asyncio.to_thread(_build)

    async def update_line_item(
        self,
        item_id: str,
        *,
        category_slug: str | None = None,
        project_slug: str | None = None,
        tax_deductible: bool | None = None,
        notes: str | None = None,
        category_source: str | None = None,
        project_source: str | None = None,
        description: str | None = None,
        item_code: str | None = None,
    ) -> bool:
        """Recategorize / reattribute / correct a single line item.

        ``None`` means "leave unchanged"; empty string means "clear". This
        is the surface the manual-correction UI calls — split-receipt
        attribution lives at the line-item level.

        ``category_source`` / ``project_source`` are stamped by the
        SuggestionEngine (``"merchant_default"`` / ``"merchant_history"`` /
        ``"llm"``) and by the user-edit path (``"user"`` / ``"user_override"``).
        Empty string means "unassigned"; same as the slug column itself.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        sets: list[str] = []
        params: list = []
        if category_slug is not None:
            sets.append("category_slug = ?")
            params.append(category_slug)
        if project_slug is not None:
            sets.append("project_slug = ?")
            params.append(project_slug)
        if tax_deductible is not None:
            sets.append("tax_deductible = ?")
            params.append(1 if tax_deductible else 0)
        if notes is not None:
            sets.append("notes = ?")
            params.append(notes)
        if category_source is not None:
            sets.append("category_source = ?")
            params.append(category_source)
        if project_source is not None:
            sets.append("project_source = ?")
            params.append(project_source)
        # WHAT was bought, as printed. Correctable after verification because
        # extraction misreads text off a document and the value is otherwise
        # frozen forever — a live invoice reads `CMP3855411ANOD` and the ledger
        # held `CMP885441ANOD`. "" is a legitimate value, not a clear-to-null:
        # some invoices print no description at all.
        if description is not None:
            sets.append("description = ?")
            params.append(description)
        if item_code is not None:
            sets.append("item_code = ?")
            params.append(item_code)
        if not sets:
            return True

        if self._db is None:
            for items in self._visible(self._mem_items).values():
                for item in items:
                    if item.get("item_id") == item_id:
                        if category_slug is not None:
                            item["category_slug"] = category_slug
                        if project_slug is not None:
                            item["project_slug"] = project_slug
                        if tax_deductible is not None:
                            item["tax_deductible"] = int(tax_deductible)
                        if notes is not None:
                            item["notes"] = notes
                        if category_source is not None:
                            item["category_source"] = category_source
                        if project_source is not None:
                            item["project_source"] = project_source
                        if description is not None:
                            item["description"] = description
                        if item_code is not None:
                            item["item_code"] = item_code
                        return True
            return False

        params.append(item_id)
        try:
            async with self._lock:
                cur = await self._db.execute(
                    f"UPDATE finance_line_items SET {', '.join(sets)} WHERE item_id = ?",
                    tuple(params),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"update_item: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to update line item %s", item_id)
            return False

    async def cascade_project_to_unowned_items(
        self, txn_id: str, project_slug: str,
    ) -> int:
        """Push a receipt-level project onto the lines nobody has decided.

        A line whose ``project_source`` is a USER decision is left alone —
        that is the split receipt, and it is the whole reason per-line
        attribution exists. Everything else (empty, or an engine stamp:
        ``learned`` / ``merchant_history`` / ``llm``) follows the header,
        because a suggestion is not a decision and a person correcting the
        receipt has just made one.

        Why this is not cosmetic: ``analytics`` attributes a line to its OWN
        project when set, falling back to the receipt's. So a header the
        user corrected while a learned line kept the engine's guess sends
        the money to the project the user just rejected — the correction
        lands in the UI and never reaches the numbers.

        The stamp follows the same rule as every other user edit here:
        ``user`` when the line was empty (a slot filled), ``user_override``
        when it carried a value (a guess replaced). Two statements rather
        than one CASE expression — whether SQLite evaluates a SET-clause
        expression against the pre- or post-update row is exactly the kind
        of subtlety that reads fine and mis-stamps every row.

        Returns the number of lines actually changed (Rule 20 — the caller
        reports this to the user, so it comes from ``rowcount``).
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        owned = tuple(sorted(_USER_DECIDED_SOURCES))
        if self._db is None:
            changed = 0
            for item in self._visible(self._mem_items).get(txn_id, []):
                if str(item.get("project_source", "") or "") in owned:
                    continue
                current = str(item.get("project_slug", "") or "")
                if current == project_slug:
                    continue
                item["project_slug"] = project_slug
                item["project_source"] = "user_override" if current else "user"
                changed += 1
            return changed

        placeholders = ", ".join("?" for _ in owned)
        base = (
            "UPDATE finance_line_items SET project_slug = ?, project_source = ? "
            "WHERE txn_id = ? "
            f"AND COALESCE(project_source, '') NOT IN ({placeholders}) "
            "AND COALESCE(project_slug, '') != ? "
        )
        changed = 0
        try:
            async with self._lock:
                for stamp, clause in (
                    ("user_override", "AND COALESCE(project_slug, '') != ''"),
                    ("user", "AND COALESCE(project_slug, '') = ''"),
                ):
                    cur = await self._db.execute(
                        base + clause,
                        (project_slug, stamp, txn_id, *owned, project_slug),
                    )
                    changed += max(0, cur.rowcount)
                    await cur.close()
                await self._db.commit()
            return changed
        except Exception as exc:
            self._last_error = f"cascade_project: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to cascade the project onto %s", txn_id)
            return 0

    async def usage_by_category(self) -> dict[str, dict[str, int]]:
        """True per-category usage counts across every surface that stores a
        category slug: line items, merchant defaults, budget scopes.

        Returns ``{slug: {"line_items": n, "merchants": n, "budgets": n}}``
        including slugs that are no longer in the taxonomy YAML (orphans) —
        the category-management UI surfaces those instead of hiding them
        (Rule 20: counts come from COUNT(*), never from a sliced list).
        Empty-string slugs (unassigned) are excluded; the UI has its own
        "uncategorised" affordance on the ledger.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        usage: dict[str, dict[str, int]] = {}

        def bump(slug: str, surface: str, n: int) -> None:
            if not slug:
                return
            row = usage.setdefault(
                slug, {"line_items": 0, "merchants": 0, "budgets": 0},
            )
            row[surface] += n

        if self._db is None:
            for items in self._visible(self._mem_items).values():
                for item in items:
                    bump(item.get("category_slug", "") or "", "line_items", 1)
            return usage

        try:
            for surface, sql in (
                ("line_items",
                 "SELECT category_slug, COUNT(*) FROM finance_line_items "
                 "WHERE category_slug != '' GROUP BY category_slug"),
                ("merchants",
                 "SELECT default_category, COUNT(*) FROM finance_merchants "
                 "WHERE default_category != '' GROUP BY default_category"),
                ("budgets",
                 "SELECT category_slug, COUNT(*) FROM finance_budgets "
                 "WHERE category_slug != '' GROUP BY category_slug"),
            ):
                cur = await self._db.execute(sql)
                rows = await cur.fetchall()
                await cur.close()
                for slug, count in rows:
                    bump(str(slug), surface, int(count))
            return usage
        except Exception as exc:
            self._last_error = f"usage_by_category: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to compute category usage")
            return usage

    async def amount_by_category(self) -> dict[str, dict[str, str]]:
        """What each category is actually WORTH: ``{slug: {currency: total}}``.

        A row count answers "how many receipt lines" — which is bookkeeping
        trivia. The question someone opening the category list is really
        asking is how much money sits in each bucket, and a count cannot
        answer it: 46 lottery lines and 46 building-material lines are the
        same number and nothing like the same amount.

        Per CURRENCY, never summed across them. This ledger holds SEK and
        USD; adding them would require an exchange rate nobody supplied, and
        inventing one to make a single tidy figure is exactly the fabrication
        Rule 16 forbids. Two currencies means two numbers.

        Verified transactions only — the same set every other spend figure
        uses, so the category list cannot disagree with the reports. Summed
        as Decimal, not float: money that renders as 412890.00000001 is worse
        than no figure at all.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        totals: dict[str, dict[str, Decimal]] = {}

        def add(slug: str, currency: str, raw: object) -> None:
            if not slug:
                return
            try:
                amount = Decimal(_normalize_amount(str(raw or "0")))
            except (InvalidOperation, ValueError):
                return
            bucket = totals.setdefault(slug, {})
            cur = (currency or "").upper() or "?"
            bucket[cur] = bucket.get(cur, Decimal("0")) + amount

        if self._db is None:
            for txn_id, items in self._visible(self._mem_items).items():
                txn = self._visible(self._mem_txns).get(txn_id) or {}
                if str(txn.get("status", "")) != TransactionStatus.VERIFIED.value:
                    continue
                for item in items:
                    add(str(item.get("category_slug", "") or ""),
                        str(txn.get("currency", "") or ""), item.get("amount"))
        else:
            try:
                cur = await self._db.execute(
                    "SELECT li.category_slug, t.currency, li.amount "
                    "FROM finance_line_items li "
                    "JOIN finance_transactions t ON t.txn_id = li.txn_id "
                    "WHERE li.category_slug != '' AND t.status = ?",
                    (TransactionStatus.VERIFIED.value,),
                )
                rows = await cur.fetchall()
                await cur.close()
            except Exception as exc:
                self._last_error = f"amount_by_category: {type(exc).__name__}: {exc}"
                self._last_error_ts = _now_iso()
                log.exception("Failed to total categories")
                return {}
            for slug, currency, amount in rows:
                add(str(slug or ""), str(currency or ""), amount)

        return {
            slug: {cur: f"{amt:.2f}" for cur, amt in sorted(by_cur.items())}
            for slug, by_cur in totals.items()
        }

    async def collapse_duplicate_budgets(self, category_slug: str) -> dict:
        """Restore the one-budget-per-scope invariant after a retag.

        ``upsert_budget`` is idempotent on
        ``(period, scope_type, scope_slug, category_slug)`` — the user
        thinks in "the groceries budget for May", not "budget #42". But
        ``retag_category`` is a raw UPDATE that bypasses that guard, so
        folding two categories that BOTH budgeted the same month leaves two
        rows for one bucket, and every budget view then shows one bucket
        twice. Merges hit this far more often than deletes do: the
        categories worth merging are the overlapping ones, and overlapping
        categories are the ones most likely to both carry a cap.

        Same currency → the caps are SUMMED, because two caps on what turns
        out to be one bucket were always one allowance split in two.
        Different currencies → both rows are LEFT ALONE and reported: there
        is no honest way to add SEK to USD here (Rule 16 forbids inventing
        the rate), and silently dropping a cap the user set is worse than a
        duplicate they have been told about.

        Returns ``{"collapsed": [...], "conflicts": [...]}`` — both true
        lists, so the caller reports what happened rather than asserting it.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        if not category_slug:
            return {"collapsed": [], "conflicts": []}

        budgets = await self.list_budgets(category_slug=category_slug)
        groups: dict[tuple[str, str, str], list] = {}
        for b in budgets:
            groups.setdefault((b.period, b.scope_type, b.scope_slug), []).append(b)

        collapsed: list[dict] = []
        conflicts: list[dict] = []
        for (period, scope_type, scope_slug), rows in groups.items():
            if len(rows) < 2:
                continue
            currencies = {(r.currency or "").upper() for r in rows}
            if len(currencies) > 1:
                conflicts.append({
                    "period": period, "scope_type": scope_type,
                    "scope_slug": scope_slug,
                    "currencies": sorted(currencies),
                    "count": len(rows),
                })
                continue
            # Oldest row survives so its budget_id (and any
            # finance_budget_consumed rows keyed to it) stay valid.
            # created_at has second precision, so two caps written in the
            # same second tie — budget_id breaks it, which only needs to be
            # deterministic, not meaningful.
            rows.sort(key=lambda r: (r.created_at or "", r.budget_id))
            keeper, doomed = rows[0], rows[1:]
            total = sum((Decimal(_normalize_amount(r.amount)) for r in rows), Decimal("0"))
            # Delete FIRST, then write the sum. `upsert_budget` resolves by
            # SCOPE TUPLE and ignores the budget_id it is handed, so with
            # duplicates still present it updates whichever row the scope
            # query happens to return first — which may be one we are about
            # to delete, silently discarding the sum (it did: the survivor
            # kept its own original amount).
            for row in doomed:
                await self.delete_budget(row.budget_id)
            await self.upsert_budget(replace(
                keeper, amount=_normalize_amount(str(total)),
            ))
            collapsed.append({
                "period": period, "scope_type": scope_type,
                "scope_slug": scope_slug,
                "merged_rows": len(rows),
                "amount": _normalize_amount(str(total)),
                "currency": keeper.currency,
            })
        return {"collapsed": collapsed, "conflicts": conflicts}

    async def learned_category_index(self) -> dict[str, dict[str, str]]:
        """What the user has already decided a line item's category is.

        This IS the receipt-learning store, and it deliberately has no
        table of its own: every categorised line on a verified transaction
        is a decision the user made or approved, so the ledger already
        holds the training set. A separate store could drift from it; a
        derived index cannot.

        Returns ``{normalized_description: {merchant_slug: slug, "*": slug}}``
        — per-merchant evidence plus a cross-merchant ``"*"`` consensus, so
        a caller can prefer "what you called this AT THIS SHOP" and fall
        back to "what you call this anywhere".

        Ambiguity is dropped, not guessed: a description the user has filed
        under two different categories equally often yields no entry, and
        the line stays uncategorised for review. Explicit ``user`` /
        ``user_override`` decisions outweigh inherited ones, which is what
        makes a correction win over the bulk-imported history it corrects.

        Unbounded on purpose (Rule 20): a recency window would silently
        miss the match that mattered. The corpus is one row per categorised
        line item — thousands, not millions — and it is read once per
        suggest run, so it is always current with no cache to invalidate.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        # description -> merchant ("*" = any) -> category -> weight
        tally: dict[str, dict[str, dict[str, float]]] = {}

        def record(desc: str, merchant: str, slug: str, source: str) -> None:
            key = normalize_item_description(desc)
            if not key or not slug:
                return
            # An explicit correction outweighs an inherited category. Same
            # spirit as the trust engine's signal weights: what the user
            # actually said beats what was merely not objected to.
            weight = 3.0 if source in _USER_DECIDED_SOURCES else 1.0
            per_desc = tally.setdefault(key, {})
            for scope in ("*", merchant) if merchant else ("*",):
                bucket = per_desc.setdefault(scope, {})
                bucket[slug] = bucket.get(slug, 0.0) + weight

        if self._db is None:
            for txn_id, items in self._visible(self._mem_items).items():
                txn = self._visible(self._mem_txns).get(txn_id) or {}
                if str(txn.get("status", "")) != TransactionStatus.VERIFIED.value:
                    continue
                for item in items:
                    record(
                        str(item.get("description", "") or ""),
                        str(txn.get("merchant_slug", "") or ""),
                        str(item.get("category_slug", "") or ""),
                        str(item.get("category_source", "") or ""),
                    )
        else:
            try:
                cur = await self._db.execute(
                    "SELECT li.description, t.merchant_slug, li.category_slug, "
                    "li.category_source FROM finance_line_items li "
                    "JOIN finance_transactions t ON t.txn_id = li.txn_id "
                    "WHERE li.category_slug != '' AND t.status = ?",
                    (TransactionStatus.VERIFIED.value,),
                )
                rows = await cur.fetchall()
                await cur.close()
            except Exception as exc:
                self._last_error = f"learned_category_index: {type(exc).__name__}: {exc}"
                self._last_error_ts = _now_iso()
                log.exception("Failed to build the learned-category index")
                return {}
            for desc, merchant, slug, source in rows:
                record(
                    str(desc or ""), str(merchant or ""),
                    str(slug or ""), str(source or ""),
                )

        index: dict[str, dict[str, str]] = {}
        for desc, scopes in tally.items():
            resolved: dict[str, str] = {}
            for scope, counts in scopes.items():
                ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
                # A tie is genuine ambiguity ("batteries" filed under both
                # household-supplies and equipment). Leaving it out is the
                # honest answer; the line stays uncategorised for review.
                if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
                    continue
                resolved[scope] = ranked[0][0]
            if resolved:
                index[desc] = resolved
        return index

    async def merchant_project_history(
        self, merchant_slug: str, *, limit: int = 50,
    ) -> list[tuple[str, str]]:
        """``(txn_id, effective_project)`` for this merchant's recent
        verified transactions — reading BOTH granularities.

        Why this exists. The receipt-level tier used to count only
        ``finance_transactions.project_slug``, and users attribute on LINES.
        Measured on a real ledger: **84** transactions carry a receipt-level
        project against **1,404** line items carrying one. At the chandlery
        the user had attributed 297 lines and set ZERO headers, so the tier
        needed 3 priors, had 0, and could never fire however many times they
        corrected it. Reading only the narrowest field silently discards most
        of the signal (Rule 27e).

        **Effective project** = the header when the user set one, else the
        single project appearing on that receipt's lines. A receipt whose
        lines point at two different projects contributes NOTHING: it is
        genuine ambiguity, and letting the dominant one win here would be
        the same "an abstention is not a vote" defect that filed a garden
        fence under a boat (Rule 20, 2026-08-10). Unattributed lines are not
        votes either — they are simply silent.

        **Engine-stamped values are not votes** (Rule 27d). Until 2026-08-12
        this read ``t.project_slug`` regardless of ``t.project_source``, so
        every draft approved as-suggested became a vote FOR the suggestion —
        the self-confirming loop that kept a corrected merchant suggesting
        the old project. Measured live: of 34 attributed receipts at one
        merchant, 9 votes for the incumbent were this engine's own
        ``merchant_history`` stamps, diluting the user's 20 corrections to
        0.588 — below the 0.66 consensus bar — so the tier stayed silent on
        evidence that reads 0.8 once only decisions count. The same filter
        applies to line stamps (``learned``), mirroring
        ``_project_rows_for_txn``. Unknown provenance (imports, legacy rows)
        still votes: that data came from the user, and the redline is only
        the engine's own output.

        Returns ``""`` as the project for a transaction with no decision at
        all, so the caller can tell "no project" apart from "not in the
        list" and compute a share over the right denominator.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        merchant = (merchant_slug or "").strip()
        if not merchant:
            return []

        if self._db is None:
            out: list[tuple[str, str]] = []
            for txn_id, txn in self._visible(self._mem_txns).items():
                if str(txn.get("status", "")) != TransactionStatus.VERIFIED.value:
                    continue
                if str(txn.get("merchant_slug", "") or "") != merchant:
                    continue
                header = str(txn.get("project_slug", "") or "")
                # This engine's own earlier stamp is not evidence (Rule 27d)
                # — with the header silenced, the receipt falls through to
                # its lines, where a user decision may still speak.
                if str(txn.get("project_source", "") or "") in _ENGINE_LINE_SOURCES:
                    header = ""
                if header:
                    out.append((txn_id, header))
                    continue
                slugs = {
                    str(i.get("project_slug", "") or "")
                    for i in self._visible(self._mem_items).get(txn_id, [])
                    if str(i.get("project_slug", "") or "")
                    and str(i.get("project_source", "") or "")
                    not in _ENGINE_LINE_SOURCES
                }
                out.append((txn_id, slugs.pop() if len(slugs) == 1 else ""))
            return out[:limit]

        engine_src = sorted(_ENGINE_LINE_SOURCES)
        marks = ", ".join("?" for _ in engine_src)
        try:
            cur = await self._db.execute(
                # COUNT(DISTINCT) is what enforces "one project or nothing":
                # a receipt whose lines disagree yields NULL, not a winner.
                # Engine-stamped line projects are excluded from the vote
                # inside the aggregate, the same way `_project_rows_for_txn`
                # blanks them (Rule 27d); the header's source check happens
                # in Python below, next to the vocabulary constant.
                "SELECT t.txn_id, t.project_slug, t.project_source, "
                f"      COUNT(DISTINCT CASE WHEN li.project_source IN ({marks}) "
                "             THEN NULL ELSE NULLIF(li.project_slug, '') END) AS n_proj, "
                f"      MIN(CASE WHEN li.project_source IN ({marks}) "
                "             THEN NULL ELSE NULLIF(li.project_slug, '') END) AS one_proj "
                "  FROM finance_transactions t "
                "  LEFT JOIN finance_line_items li ON li.txn_id = t.txn_id "
                " WHERE t.merchant_slug = ? AND t.status = ? "
                " GROUP BY t.txn_id, t.project_slug, t.project_source "
                " ORDER BY t.txn_date DESC, t.txn_id DESC "
                " LIMIT ?",
                (*engine_src, *engine_src, merchant,
                 TransactionStatus.VERIFIED.value, max(1, int(limit))),
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception as exc:
            self._last_error = f"merchant_project_history: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read merchant project history")
            return []

        history: list[tuple[str, str]] = []
        for txn_id, header, header_src, n_proj, one_proj in rows:
            # An engine-stamped header is this engine's own earlier answer
            # coming back as evidence (Rule 27d) — silence it and let the
            # receipt's user-decided lines speak instead, if any do.
            if str(header_src or "") in _ENGINE_LINE_SOURCES:
                header = ""
            if header:
                history.append((str(txn_id), str(header)))
            elif int(n_proj or 0) == 1 and one_proj:
                history.append((str(txn_id), str(one_proj)))
            else:
                history.append((str(txn_id), ""))
        return history

    async def sibling_project_history(
        self, parent_hash12: str, *, exclude_txn_id: str = "",
    ) -> list[tuple[str, str]]:
        """``(txn_id, effective_project)`` for every OTHER receipt split from
        the same photo — the ``split_from_multi_receipt:<parent12>:…`` lineage.

        Why (2026-08-16). Three receipts photographed together are one
        errand: same trip, same day, usually the same project. When the user
        has already filed one of them (the Marina berth → boatlife-scampi),
        that is the strongest context the sibling chandlery receipt will
        ever get — and it is invisible to every merchant-keyed tier, because
        a merchant born from the split has no history at all. The owner's
        words: "the model is not smart enough to see relevant merchants for
        projects, that context must be used".

        Same evidence rules as ``merchant_project_history``: the header when
        the USER set it, else the single user-decided project on the lines;
        engine stamps are not votes (Rule 27d); a split receipt contributes
        nothing. Reads verified AND draft siblings — a sibling the user
        approved a minute ago is precisely the signal.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        key = (parent_hash12 or "").strip()
        if not key:
            return []
        needle = f"split_from_multi_receipt:{key}:"

        if self._db is None:
            out: list[tuple[str, str]] = []
            for txn_id, txn in self._visible(self._mem_txns).items():
                if txn_id == exclude_txn_id:
                    continue
                # Same column the SQL branch reads (`audit_flags_json`), so the
                # two backends cannot disagree about which rows are siblings.
                try:
                    flags = json.loads(txn.get("audit_flags_json") or "[]")
                except (TypeError, ValueError):
                    flags = []
                if not any(str(f).startswith(needle) for f in flags):
                    continue
                if str(txn.get("status", "")) not in (
                    TransactionStatus.VERIFIED.value, TransactionStatus.DRAFT.value,
                ):
                    continue
                header = str(txn.get("project_slug", "") or "")
                if str(txn.get("project_source", "") or "") in _ENGINE_LINE_SOURCES:
                    header = ""
                if header:
                    out.append((txn_id, header))
                    continue
                slugs = {
                    str(i.get("project_slug", "") or "")
                    for i in self._visible(self._mem_items).get(txn_id, [])
                    if str(i.get("project_slug", "") or "")
                    and str(i.get("project_source", "") or "") not in _ENGINE_LINE_SOURCES
                }
                out.append((txn_id, slugs.pop() if len(slugs) == 1 else ""))
            return out

        engine_src = sorted(_ENGINE_LINE_SOURCES)
        marks = ", ".join("?" for _ in engine_src)
        try:
            cur = await self._db.execute(
                "SELECT t.txn_id, t.project_slug, t.project_source, "
                f"      COUNT(DISTINCT CASE WHEN li.project_source IN ({marks}) "
                "             THEN NULL ELSE NULLIF(li.project_slug, '') END) AS n_proj, "
                f"      MIN(CASE WHEN li.project_source IN ({marks}) "
                "             THEN NULL ELSE NULLIF(li.project_slug, '') END) AS one_proj "
                "  FROM finance_transactions t "
                "  LEFT JOIN finance_line_items li ON li.txn_id = t.txn_id "
                " WHERE t.audit_flags_json LIKE ? AND t.txn_id != ? "
                "   AND t.status IN (?, ?) "
                " GROUP BY t.txn_id, t.project_slug, t.project_source",
                (*engine_src, *engine_src, f'%"{needle}%', exclude_txn_id or "",
                 TransactionStatus.VERIFIED.value, TransactionStatus.DRAFT.value),
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception as exc:
            self._last_error = f"sibling_project_history: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read sibling project history")
            return []
        history: list[tuple[str, str]] = []
        for txn_id, header, header_src, n_proj, one_proj in rows:
            if str(header_src or "") in _ENGINE_LINE_SOURCES:
                header = ""
            if header:
                history.append((str(txn_id), str(header)))
            elif int(n_proj or 0) == 1 and one_proj:
                history.append((str(txn_id), str(one_proj)))
            else:
                history.append((str(txn_id), ""))
        return history

    async def split_children(self, parent_hash12: str) -> list[tuple[str, str]]:
        """``(txn_id, status)`` for EVERY receipt split from the same photo,
        any status — the undo-split reader (hardening #2, 2026-08-16).

        Distinct from ``sibling_project_history`` on purpose: that one reads
        verified+draft only and answers "what project?"; this one must see a
        VERIFIED child too, because an undo that quietly rejected a receipt
        the user had already approved would destroy a decision.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        key = (parent_hash12 or "").strip()
        if not key:
            return []
        needle = f"split_from_multi_receipt:{key}:"
        if self._db is None:
            out: list[tuple[str, str]] = []
            for txn_id, txn in self._visible(self._mem_txns).items():
                try:
                    flags = json.loads(txn.get("audit_flags_json") or "[]")
                except (TypeError, ValueError):
                    flags = []
                if any(str(f).startswith(needle) for f in flags):
                    out.append((txn_id, str(txn.get("status", "") or "")))
            return out
        try:
            cur = await self._db.execute(
                "SELECT txn_id, status FROM finance_transactions WHERE audit_flags_json LIKE ?",
                (f'%"{needle}%',),
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception as exc:
            self._last_error = f"split_children: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read split children")
            return []
        return [(str(r[0]), str(r[1] or "")) for r in rows]

    # ────────────────────────────────────────────────────────────────────
    # Intake names — where a file that arrived under one name was filed.
    # Read by the photo route (finance/photo_links.py).
    # ────────────────────────────────────────────────────────────────────
    async def record_intake_name(
        self, intake_name: str, logical_path: str, txn_id: str = "",
    ) -> bool:
        """Remember that the file which arrived as ``intake_name`` now lives
        at ``logical_path``. The latest filing wins for a reused name."""
        self._require_visible()
        if (await self.private_receipt(logical_path, txn_id=txn_id)
                or await self.private_receipt(f"finance/inbox/{intake_name}")):
            return False
        if not self._initialized:
            await self.initialize()
        name = (intake_name or "").strip()
        target = (logical_path or "").replace("\\", "/").strip()
        if not name or not target:
            return False
        row = {
            "intake_name": name,
            "logical_path": target,
            "txn_id": (txn_id or "").strip(),
            "recorded_at": _now_iso(),
        }
        if self._db is None:
            self._mem_intake_names[name] = row
            return True
        try:
            await self._db.execute(
                "INSERT OR REPLACE INTO finance_intake_names "
                "(intake_name, logical_path, txn_id, recorded_at) VALUES (?, ?, ?, ?)",
                (row["intake_name"], row["logical_path"], row["txn_id"], row["recorded_at"]),
            )
            await self._db.commit()
            return True
        except Exception as exc:
            self._last_error = f"record_intake_name: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to record intake name %s", name)
            return False

    async def intake_name_target(self, intake_name: str) -> dict | None:
        """``{logical_path, txn_id}`` recorded for ``intake_name``, or None."""
        self._require_visible()
        if await self.private_receipt(f"finance/inbox/{intake_name}"):
            return None
        if not self._initialized:
            await self.initialize()
        name = (intake_name or "").strip()
        if not name:
            return None
        if self._db is None:
            row = self._mem_intake_names.get(name)
            return {"logical_path": row["logical_path"], "txn_id": row["txn_id"]} if row else None
        try:
            db = self._db_read or self._db
            cur = await db.execute(
                "SELECT logical_path, txn_id FROM finance_intake_names WHERE intake_name = ?",
                (name,),
            )
            hit = await cur.fetchone()
            await cur.close()
        except Exception:
            log.debug("intake_name_target failed for %s", name, exc_info=True)
            return None
        if hit is None:
            return None
        return {"logical_path": str(hit[0] or ""), "txn_id": str(hit[1] or "")}

    async def attachments_for_content_hash(self, content_hash: str) -> list[tuple[str, str]]:
        """``(txn_id, source_file)`` for every row of any status whose
        receipt file has exactly this SHA-256 — the rows a byte-identical
        second copy was deduplicated onto."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        digest = (content_hash or "").strip()
        if not digest:
            return []
        if self._db is None:
            return [
                (tid, str(txn.get("source_file", "") or ""))
                for tid, txn in self._visible(self._mem_txns).items()
                if str(txn.get("content_hash", "") or "") == digest
            ]
        try:
            db = self._db_read or self._db
            cur = await db.execute(
                "SELECT txn_id, source_file FROM finance_transactions WHERE content_hash = ?",
                (digest,),
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception:
            log.debug("attachments_for_content_hash failed", exc_info=True)
            return []
        return [(str(r[0]), str(r[1] or "")) for r in rows]

    async def find_by_content_hash_prefix(self, prefix12: str) -> str:
        """The txn_id whose content_hash starts with ``prefix12`` — the split
        PARENT, resolved from a child's lineage flag. ``""`` when none or
        ambiguous (a 12-hex prefix collision is astronomically unlikely, but
        "" beats a guess). Any status."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        pfx = (prefix12 or "").strip()
        if len(pfx) < 8:
            return ""
        if self._db is None:
            hits = [tid for tid, txn in self._visible(self._mem_txns).items()
                    if str(txn.get("content_hash", "") or "").startswith(pfx)]
            return hits[0] if len(hits) == 1 else ""
        try:
            cur = await self._db.execute(
                "SELECT txn_id FROM finance_transactions WHERE content_hash LIKE ? LIMIT 2",
                (pfx + "%",),
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception:
            log.debug("find_by_content_hash_prefix failed", exc_info=True)
            return ""
        return str(rows[0][0]) if len(rows) == 1 else ""

    async def merchant_category_rows(self) -> list[tuple[str, str, str]]:
        """``(merchant_slug, category_slug, category_source)`` for every
        categorised line on a verified transaction.

        The raw evidence behind the merchant-consensus tier. Returns ROWS
        rather than a resolved index for the same reason
        ``project_training_rows`` does: the thresholds that decide when a
        shop may speak are STRATEGY and live in the skill YAML (Rule 12), so
        the ledger's job is to hand over what happened, not to judge it.

        ``category_source`` is carried out deliberately — the consumer keeps
        only the user's own decisions. An engine-set category feeding the
        index that produces engine-set categories is a generalisation that
        gets stronger every time it fires (Rule 27d), and on this vault the
        difference is 3,617 honest training rows against 5,785 contaminated
        ones.

        Unbounded, like its sibling: a recency window would silently drop
        the shop you have not visited this quarter, and "silently" is the
        problem (Rule 20).
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        rows: list[tuple[str, str, str]] = []
        if self._db is None:
            for txn_id, items in self._visible(self._mem_items).items():
                txn = self._visible(self._mem_txns).get(txn_id) or {}
                if str(txn.get("status", "")) != TransactionStatus.VERIFIED.value:
                    continue
                merchant = str(txn.get("merchant_slug", "") or "")
                for item in items:
                    slug = str(item.get("category_slug", "") or "")
                    if merchant and slug:
                        rows.append(
                            (merchant, slug, str(item.get("category_source", "") or "")),
                        )
            return rows

        try:
            cur = await self._db.execute(
                "SELECT t.merchant_slug, li.category_slug, li.category_source "
                "FROM finance_line_items li "
                "JOIN finance_transactions t ON t.txn_id = li.txn_id "
                "WHERE li.category_slug != '' AND t.merchant_slug != '' AND t.status = ?",
                (TransactionStatus.VERIFIED.value,),
            )
            fetched = await cur.fetchall()
            await cur.close()
        except Exception as exc:
            self._last_error = f"merchant_category_rows: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read merchant-category training rows")
            return []
        return [
            (str(m or ""), str(c or ""), str(s or ""))
            for m, c, s in fetched
            if m and c
        ]

    async def project_training_rows(self) -> list[ProjectTrainingRow]:
        """Every verified line item, for the project training loop.

        The companion to ``learned_category_index`` — but it returns ROWS,
        not a resolved index, because the project decision needs knobs the
        ledger has no business holding (how much consensus is enough, how
        far a merchant name may fold, which words carry product identity).
        Those live in the project-attribution skill's YAML and are applied
        by ``finance.project_learning``; this method's whole job is to hand
        over the evidence.

        **Unattributed lines are included, and that is the point.** An empty
        project is usually a DECISION ("ordinary household spend, belongs to
        no project"), unlike an empty category which is merely unfinished.
        The learner divides attributed by total per merchant to decide
        whether it may generalise there at all, so a corpus of only the
        attributed rows would make every merchant look fully attributed and
        re-open exactly the over-reach the gate exists to close.

        Verified only, unbounded, no cache — same contract as the category
        index, for the same reason: a recency window on this query would
        silently drop the match that mattered, and the corpus is one row per
        line item. Each row also carries ``txn_id`` and ``decided_at`` so the
        learner can tell which decision came last. Older rows stay in the
        corpus; a lifetime majority still outranks that recent run.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        rows: list[ProjectTrainingRow] = []
        if self._db is None:
            for txn_id, items in self._visible(self._mem_items).items():
                txn = self._visible(self._mem_txns).get(txn_id) or {}
                if str(txn.get("status", "")) != TransactionStatus.VERIFIED.value:
                    continue
                rows.extend(_project_rows_for_txn(
                    merchant_slug=str(txn.get("merchant_slug", "") or ""),
                    txn_project=str(txn.get("project_slug", "") or ""),
                    txn_project_source=str(txn.get("project_source", "") or ""),
                    txn_id=str(txn_id or ""),
                    decided_at=str(
                        txn.get("verified_at") or txn.get("txn_date") or "",
                    ),
                    items=[
                        (
                            str(item.get("description", "") or ""),
                            str(item.get("category_slug", "") or ""),
                            str(item.get("project_slug", "") or ""),
                            str(item.get("project_source", "") or ""),
                        )
                        for item in items
                    ],
                ))
            return rows

        try:
            cur = await self._db.execute(
                "SELECT li.txn_id, li.description, t.merchant_slug, li.category_slug, "
                "li.project_slug, li.project_source, t.project_slug, t.project_source, "
                "COALESCE(NULLIF(t.verified_at, ''), t.txn_date, '') "
                "FROM finance_line_items li "
                "JOIN finance_transactions t ON t.txn_id = li.txn_id "
                "WHERE t.status = ?",
                (TransactionStatus.VERIFIED.value,),
            )
            fetched = await cur.fetchall()
            await cur.close()
        except Exception as exc:
            self._last_error = f"project_training_rows: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read the project training rows")
            return []

        grouped: dict[str, dict] = {}
        for txn_id, desc, merchant, category, project, source, t_proj, t_src, decided_at in fetched:
            bucket = grouped.setdefault(str(txn_id or ""), {
                "merchant": str(merchant or ""),
                "txn_project": str(t_proj or ""),
                "txn_project_source": str(t_src or ""),
                "decided_at": str(decided_at or ""),
                "items": [],
            })
            bucket["items"].append((
                str(desc or ""), str(category or ""),
                str(project or ""), str(source or ""),
            ))
        for txn_id, bucket in grouped.items():
            rows.extend(_project_rows_for_txn(
                merchant_slug=bucket["merchant"],
                txn_project=bucket["txn_project"],
                txn_project_source=bucket["txn_project_source"],
                txn_id=txn_id,
                decided_at=bucket["decided_at"],
                items=bucket["items"],
            ))
        return rows

    async def retag_category(
        self,
        old_slug: str,
        new_slug: str,
        *,
        set_source: str | None = None,
    ) -> dict[str, int]:
        """Move every reference of ``old_slug`` to ``new_slug`` — one
        transaction across line items, merchant defaults, and budgets.

        The companion to a taxonomy rename/delete: slugs are stable
        identifiers, so the taxonomy file and the ledger MUST move together
        or every old-slug row becomes an orphan. ``set_source`` optionally
        restamps ``category_source`` on retagged line items (the
        delete-reassign path stamps ``"user"`` — the user decided where the
        bucket's contents go; a pure rename leaves sources untouched).

        Returns per-surface retagged counts (Rule 20 — the caller reports
        these to the user, so they come from ``rowcount``, not guesses).
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        counts = {"line_items": 0, "merchants": 0, "budgets": 0}
        if not old_slug or old_slug == new_slug:
            return counts

        if self._db is None:
            for items in self._visible(self._mem_items).values():
                for item in items:
                    if item.get("category_slug") == old_slug:
                        item["category_slug"] = new_slug
                        if set_source is not None:
                            item["category_source"] = set_source
                        counts["line_items"] += 1
            return counts

        try:
            async with self._lock:
                if set_source is not None:
                    cur = await self._db.execute(
                        "UPDATE finance_line_items SET category_slug = ?, "
                        "category_source = ? WHERE category_slug = ?",
                        (new_slug, set_source, old_slug),
                    )
                else:
                    cur = await self._db.execute(
                        "UPDATE finance_line_items SET category_slug = ? "
                        "WHERE category_slug = ?",
                        (new_slug, old_slug),
                    )
                counts["line_items"] = cur.rowcount
                await cur.close()

                cur = await self._db.execute(
                    "UPDATE finance_merchants SET default_category = ? "
                    "WHERE default_category = ?",
                    (new_slug, old_slug),
                )
                counts["merchants"] = cur.rowcount
                await cur.close()

                cur = await self._db.execute(
                    "UPDATE finance_budgets SET category_slug = ? "
                    "WHERE category_slug = ?",
                    (new_slug, old_slug),
                )
                counts["budgets"] = cur.rowcount
                await cur.close()

                await self._db.commit()
            return counts
        except Exception as exc:
            self._last_error = f"retag_category: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception(
                "Failed to retag category %s -> %s", old_slug, new_slug,
            )
            raise

    async def count_merchant_references(self, merchant_slug: str) -> dict[str, int]:
        """How many rows point at this merchant — ``{transactions, budgets}``.

        The gate for a merchant DELETE: deleting a merchant that still owns
        transactions would orphan every one of them (the slug is the only
        link), so the caller refuses and offers a merge instead. True counts
        from ``COUNT(*)``, never a sliced list (Rule 20).
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        counts = {"transactions": 0, "budgets": 0}
        if not merchant_slug:
            return counts
        if self._db is None:
            # ``_mem_txns`` values are DICTS, not Transaction objects — the
            # same shape ``retag_category`` walks for ``_mem_items``.
            counts["transactions"] = sum(
                1 for t in self._visible(self._mem_txns).values()
                if t.get("merchant_slug") == merchant_slug
            )
            return counts
        async with self._lock:
            cur = await self._db.execute(
                "SELECT COUNT(*) FROM finance_transactions WHERE merchant_slug = ?",
                (merchant_slug,),
            )
            row = await cur.fetchone()
            counts["transactions"] = int(row[0]) if row else 0
            await cur.close()
            cur = await self._db.execute(
                "SELECT COUNT(*) FROM finance_budgets "
                "WHERE scope_type = 'merchant' AND scope_slug = ?",
                (merchant_slug,),
            )
            row = await cur.fetchone()
            counts["budgets"] = int(row[0]) if row else 0
            await cur.close()
        return counts

    async def retag_merchant(self, old_slug: str, new_slug: str) -> dict[str, int]:
        """Move every reference of ``old_slug`` to ``new_slug`` — one
        transaction across transactions and merchant-scoped budgets.

        The merchant twin of ``retag_category``, and it exists for the same
        reason: the slug is a stable identifier, so the merchant registry and
        the ledger MUST move together or every old-slug row becomes an orphan
        the user can no longer find by merchant.

        Deliberately does NOT restamp any ``*_source`` column. A category
        retag stamps ``user`` because deciding two buckets are one thing is a
        judgement about how every line is CLASSIFIED; deciding two merchant
        records are the same shop changes only WHO the counterparty was, and
        leaves each line's category provenance exactly as it was.

        Returns per-surface counts from ``rowcount`` (Rule 20 — the caller
        reports these to the user, so they are measured, not estimated).
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        counts = {"transactions": 0, "budgets": 0}
        if not old_slug or old_slug == new_slug:
            return counts

        if self._db is None:
            for txn in self._visible(self._mem_txns).values():
                if txn.get("merchant_slug") == old_slug:
                    txn["merchant_slug"] = new_slug
                    counts["transactions"] += 1
            return counts

        try:
            async with self._lock:
                cur = await self._db.execute(
                    "UPDATE finance_transactions SET merchant_slug = ? "
                    "WHERE merchant_slug = ?",
                    (new_slug, old_slug),
                )
                counts["transactions"] = cur.rowcount
                await cur.close()

                cur = await self._db.execute(
                    "UPDATE finance_budgets SET scope_slug = ? "
                    "WHERE scope_type = 'merchant' AND scope_slug = ?",
                    (new_slug, old_slug),
                )
                counts["budgets"] = cur.rowcount
                await cur.close()

                await self._db.commit()
            return counts
        except Exception as exc:
            self._last_error = f"retag_merchant: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception(
                "Failed to retag merchant %s -> %s", old_slug, new_slug,
            )
            raise

    async def retag_project(self, old_slug: str, new_slug: str) -> dict:
        """Move every ledger reference of one project onto another.

        The project-merge companion to ``retag_merchant``. Transactions,
        line items, and project-scoped budgets change slug. A line item
        moves even when its receipt header names a different project —
        that line's money is what the project views add up.

        Deliberately does NOT restamp ``project_source``. Deciding two
        projects are one piece of work changes which project the row
        belongs to, not who decided the attribution. The same judgement
        ``retag_merchant`` makes about ``merchant_source``.

        Project budgets that share ``(period, category_slug)`` with the
        survivor have their amounts added when the currency matches.
        A different currency is moved onto the survivor and reported in
        ``budget_conflicts`` — the amounts are not added, and the row is
        not left pointing at a project that is about to disappear.
        Overlapping ``finance_budget_consumed`` rows (the same receipt
        already counted against the survivor's cap) are dropped; the
        others move with the cap.

        Returns measured counts plus ``txn_ids`` / ``txn_dates`` for the
        markdown mirrors. Empty or identical slugs change nothing, so an
        unassigned receipt (``project_slug`` "") is never swept in.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        counts: dict = {
            "transactions": 0,
            "line_items": 0,
            "budgets": 0,
            "budgets_combined": 0,
            "budget_conflicts": [],
            "txn_ids": [],
            "txn_dates": {},
        }
        if not old_slug or not new_slug or old_slug == new_slug:
            return counts

        if self._db is None:
            self._retag_project_memory(old_slug, new_slug, counts)
            counts["txn_ids"] = sorted(counts["txn_dates"])
            return counts

        try:
            async with self._lock:
                cur = await self._db.execute(
                    "SELECT txn_id, txn_date FROM finance_transactions "
                    "WHERE project_slug = ?",
                    (old_slug,),
                )
                for txn_id, txn_date in await cur.fetchall():
                    counts["txn_dates"][txn_id] = txn_date or ""
                await cur.close()

                cur = await self._db.execute(
                    "SELECT li.txn_id, t.txn_date FROM finance_line_items li "
                    "JOIN finance_transactions t ON t.txn_id = li.txn_id "
                    "WHERE li.project_slug = ?",
                    (old_slug,),
                )
                for txn_id, txn_date in await cur.fetchall():
                    counts["txn_dates"].setdefault(txn_id, txn_date or "")
                await cur.close()

                cur = await self._db.execute(
                    "UPDATE finance_transactions SET project_slug = ? "
                    "WHERE project_slug = ?",
                    (new_slug, old_slug),
                )
                counts["transactions"] = max(0, cur.rowcount)
                await cur.close()

                cur = await self._db.execute(
                    "UPDATE finance_line_items SET project_slug = ? "
                    "WHERE project_slug = ?",
                    (new_slug, old_slug),
                )
                counts["line_items"] = max(0, cur.rowcount)
                await cur.close()

                await self._retag_project_budgets_sql(old_slug, new_slug, counts)
                await self._db.commit()
            counts["txn_ids"] = sorted(counts["txn_dates"])
            return counts
        except Exception as exc:
            self._last_error = f"retag_project: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception(
                "Failed to retag project %s -> %s", old_slug, new_slug,
            )
            try:
                await self._db.rollback()
            except Exception:  # pragma: no cover — rollback is best-effort
                log.debug("retag_project rollback failed", exc_info=True)
            raise

    def _retag_project_memory(self, old_slug: str, new_slug: str, counts: dict) -> None:
        for txn_id, txn in self._visible(self._mem_txns).items():
            if txn.get("project_slug") == old_slug:
                counts["txn_dates"][txn_id] = str(txn.get("txn_date") or "")
                txn["project_slug"] = new_slug
                counts["transactions"] += 1
        for txn_id, items in self._visible(self._mem_items).items():
            for item in items:
                if item.get("project_slug") == old_slug:
                    item["project_slug"] = new_slug
                    counts["line_items"] += 1
                    txn = self._visible(self._mem_txns).get(txn_id) or {}
                    counts["txn_dates"].setdefault(
                        txn_id, str(txn.get("txn_date") or ""),
                    )
        source_ids = [
            bid for bid, row in self._mem_budgets.items()
            if row.get("scope_type") == "project" and row.get("scope_slug") == old_slug
        ]
        for bid in source_ids:
            row = self._mem_budgets.get(bid)
            if row is None or row.get("scope_slug") != old_slug:
                continue
            self._fold_project_budget_memory(row, new_slug, counts)

    def _fold_project_budget_memory(self, row: dict, new_slug: str, counts: dict) -> None:
        src_cur = str(row.get("currency") or "").upper()
        candidates = [
            other for other in self._mem_budgets.values()
            if other.get("budget_id") != row.get("budget_id")
            and other.get("scope_type") == "project"
            and other.get("scope_slug") == new_slug
            and other.get("period") == row.get("period")
            and other.get("category_slug") == row.get("category_slug")
        ]
        same = [
            other for other in candidates
            if str(other.get("currency") or "").upper() == src_cur
        ]
        if not candidates:
            row["scope_slug"] = new_slug
            row["updated_at"] = _now_iso()
            counts["budgets"] += 1
            return
        if not same:
            row["scope_slug"] = new_slug
            row["updated_at"] = _now_iso()
            counts["budgets"] += 1
            counts["budget_conflicts"].append({
                "period": row.get("period") or "",
                "category_slug": row.get("category_slug") or "",
                "budget_id": row.get("budget_id") or "",
                "currencies": sorted({
                    src_cur,
                    *(str(other.get("currency") or "").upper() for other in candidates),
                }),
            })
            return
        keeper = same[0]
        keeper["amount"] = _normalize_amount(str(
            Decimal(_normalize_amount(str(keeper.get("amount") or "0")))
            + Decimal(_normalize_amount(str(row.get("amount") or "0")))
        ))
        if not str(keeper.get("notes") or "").strip() and str(row.get("notes") or "").strip():
            keeper["notes"] = row.get("notes") or ""
        keeper["updated_at"] = _now_iso()
        keep_txns = {
            c["txn_id"] for c in self._mem_consumed
            if c["budget_id"] == keeper["budget_id"]
        }
        kept: list[dict] = []
        for consumed in self._mem_consumed:
            if consumed["budget_id"] != row["budget_id"]:
                kept.append(consumed)
                continue
            if consumed["txn_id"] in keep_txns:
                continue
            consumed["budget_id"] = keeper["budget_id"]
            kept.append(consumed)
        self._mem_consumed = kept
        del self._mem_budgets[row["budget_id"]]
        counts["budgets"] += 1
        counts["budgets_combined"] += 1

    async def _retag_project_budgets_sql(
        self, old_slug: str, new_slug: str, counts: dict,
    ) -> None:
        cur = await self._db.execute(
            "SELECT budget_id, period, category_slug, amount, currency, notes "
            "FROM finance_budgets WHERE scope_type = 'project' AND scope_slug = ?",
            (old_slug,),
        )
        sources = await cur.fetchall()
        await cur.close()
        now = _now_iso()
        for budget_id, period, category, amount, currency, notes in sources:
            cur = await self._db.execute(
                "SELECT budget_id, amount, currency, notes FROM finance_budgets "
                "WHERE period = ? AND scope_type = 'project' AND scope_slug = ? "
                "AND category_slug = ? AND budget_id != ?",
                (period, new_slug, category, budget_id),
            )
            candidates = await cur.fetchall()
            await cur.close()
            src_cur = (currency or "").upper()
            same = [row for row in candidates if (row[2] or "").upper() == src_cur]
            if not candidates:
                await self._db.execute(
                    "UPDATE finance_budgets SET scope_slug = ?, updated_at = ? "
                    "WHERE budget_id = ?",
                    (new_slug, now, budget_id),
                )
                counts["budgets"] += 1
                continue
            if not same:
                await self._db.execute(
                    "UPDATE finance_budgets SET scope_slug = ?, updated_at = ? "
                    "WHERE budget_id = ?",
                    (new_slug, now, budget_id),
                )
                counts["budgets"] += 1
                counts["budget_conflicts"].append({
                    "period": period or "",
                    "category_slug": category or "",
                    "budget_id": budget_id,
                    "currencies": sorted({
                        src_cur, *((row[2] or "").upper() for row in candidates),
                    }),
                })
                continue
            keeper_id, keeper_amount, _keeper_cur, keeper_notes = same[0]
            combined = _normalize_amount(str(
                Decimal(_normalize_amount(str(keeper_amount or "0")))
                + Decimal(_normalize_amount(str(amount or "0")))
            ))
            kept_notes = keeper_notes or ""
            if not str(kept_notes).strip() and str(notes or "").strip():
                kept_notes = notes or ""
            await self._db.execute(
                "UPDATE finance_budgets SET amount = ?, notes = ?, updated_at = ? "
                "WHERE budget_id = ?",
                (combined, kept_notes, now, keeper_id),
            )
            await self._move_budget_consumed(budget_id, keeper_id)
            await self._db.execute(
                "DELETE FROM finance_budgets WHERE budget_id = ?",
                (budget_id,),
            )
            counts["budgets"] += 1
            counts["budgets_combined"] += 1

    async def _move_budget_consumed(self, source_id: str, keeper_id: str) -> None:
        """Move consumption rows onto ``keeper_id``. A receipt already
        counted against the keeper is dropped so the cap is not charged twice."""
        cur = await self._db.execute(
            "SELECT txn_id FROM finance_budget_consumed WHERE budget_id = ?",
            (keeper_id,),
        )
        keeper_txns = {row[0] for row in await cur.fetchall()}
        await cur.close()
        cur = await self._db.execute(
            "SELECT txn_id FROM finance_budget_consumed WHERE budget_id = ?",
            (source_id,),
        )
        source_txns = [row[0] for row in await cur.fetchall()]
        await cur.close()
        for txn_id in source_txns:
            if txn_id in keeper_txns:
                await self._db.execute(
                    "DELETE FROM finance_budget_consumed "
                    "WHERE budget_id = ? AND txn_id = ?",
                    (source_id, txn_id),
                )
            else:
                await self._db.execute(
                    "UPDATE finance_budget_consumed SET budget_id = ? "
                    "WHERE budget_id = ? AND txn_id = ?",
                    (keeper_id, source_id, txn_id),
                )

    async def update_transaction_meta(
        self,
        txn_id: str,
        *,
        project_slug: str | None = None,
        project_source: str | None = None,
        notes: str | None = None,
        merchant_slug: str | None = None,
        merchant_source: str | None = None,
        spend_kind: str | None = None,
        txn_type: str | None = None,
        txn_date: str | None = None,
    ) -> bool:
        """Update transaction-level fields (project, notes, sources, merchant).

        Companion to ``update_line_item`` for fields that live on the
        transaction row itself rather than per-line. ``None`` means leave
        unchanged; empty string means clear. ``merchant_slug`` re-points the
        transaction at a different merchant (used by the merchant-suggestion
        approval flow). Returns True iff a row was updated (or no-op when
        ``sets`` is empty — same contract as ``update_line_item``).

        ``txn_date`` corrects WHEN the transaction happened. This layer writes
        what it is given, so the caller validates the format AND relocates the
        markdown mirror: the verified-transaction path embeds ``YYYY-MM``
        (``storage.transaction_path``), so a date crossing a month boundary
        changes where the record belongs on disk. It also moves the row
        between reporting periods, so the caller invalidates the summary
        cache.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        sets: list[str] = []
        params: list = []
        if project_slug is not None:
            sets.append("project_slug = ?")
            params.append(project_slug)
        if project_source is not None:
            sets.append("project_source = ?")
            params.append(project_source)
        if notes is not None:
            sets.append("notes = ?")
            params.append(notes)
        if merchant_slug is not None:
            sets.append("merchant_slug = ?")
            params.append(merchant_slug)
        if merchant_source is not None:
            sets.append("merchant_source = ?")
            params.append(normalize_merchant_source(merchant_source))
        if spend_kind is not None:
            sets.append("spend_kind = ?")
            params.append(normalize_spend_kind(spend_kind))
        if txn_type is not None:
            sets.append("txn_type = ?")
            params.append(normalize_txn_type(txn_type))
        if txn_date is not None:
            sets.append("txn_date = ?")
            params.append(txn_date)
        if not sets:
            return True

        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            if project_slug is not None:
                row["project_slug"] = project_slug
            if project_source is not None:
                row["project_source"] = project_source
            if notes is not None:
                row["notes"] = notes
            if merchant_slug is not None:
                row["merchant_slug"] = merchant_slug
            if merchant_source is not None:
                row["merchant_source"] = normalize_merchant_source(merchant_source)
            if spend_kind is not None:
                row["spend_kind"] = normalize_spend_kind(spend_kind)
            if txn_type is not None:
                row["txn_type"] = normalize_txn_type(txn_type)
            if txn_date is not None:
                row["txn_date"] = txn_date
            return True

        params.append(txn_id)
        try:
            async with self._lock:
                cur = await self._db.execute(
                    f"UPDATE finance_transactions SET {', '.join(sets)} WHERE txn_id = ?",
                    tuple(params),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"update_meta: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to update transaction %s meta", txn_id)
            return False

    async def patch_payment_fields(
        self,
        txn_id: str,
        *,
        payment_status: PaymentStatus | str | None = None,
        payment_status_source: str | None = None,
        paid_date: str | None = None,
        paid_amount: str | None = None,
        due_date: str | None = None,
        reconciled: bool | None = None,
        reconciled_date: str | None = None,
        reimbursable: bool | None = None,
        reimbursed: bool | None = None,
        tags: tuple[str, ...] | list[str] | None = None,
    ) -> bool:
        """Update settlement state on a transaction row.

        ``None`` means leave unchanged; an empty string/list CLEARS. Mirrors
        ``patch_vat_fields``' contract exactly so callers don't have to learn a
        second convention.

        Note there is no ``overdue`` parameter and never will be — overdue is
        derived from ``due_date`` + ``payment_status`` at read time
        (``types.is_overdue``), because a stored one is correct on the day it
        is written and wrong every day after.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        sets: list[str] = []
        params: list = []
        mem: dict[str, object] = {}

        def _set(column: str, value: object) -> None:
            sets.append(f"{column} = ?")
            params.append(value)
            mem[column] = value

        if payment_status is not None:
            value = (
                payment_status.value
                if isinstance(payment_status, PaymentStatus)
                else str(payment_status)
            )
            # Reject an unknown status rather than writing a value the reader
            # will silently degrade to UNKNOWN — a silent downgrade of the
            # user's own statement about their money is worse than an error.
            PaymentStatus(value)
            _set("payment_status", value)
        if payment_status_source is not None:
            _set("payment_status_source", payment_status_source)
        if paid_date is not None:
            _set("paid_date", paid_date)
        if paid_amount is not None:
            _set("paid_amount", paid_amount)
        if due_date is not None:
            # Settable here (not only at creation) because "when is this owed"
            # is a fact the user learns from the invoice, often after the
            # record already exists. Feeds the COMPUTED overdue read — there
            # is still no stored overdue flag.
            _set("due_date", due_date)
        if reconciled is not None:
            _set("reconciled", 1 if reconciled else 0)
        if reconciled_date is not None:
            _set("reconciled_date", reconciled_date)
        if reimbursable is not None:
            _set("reimbursable", 1 if reimbursable else 0)
        if reimbursed is not None:
            _set("reimbursed", 1 if reimbursed else 0)
        if tags is not None:
            _set("tags_json", json.dumps(list(tags), ensure_ascii=False))
        if not sets:
            return True

        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            row.update(mem)
            return True

        params.append(txn_id)
        try:
            async with self._lock:
                cur = await self._db.execute(
                    f"UPDATE finance_transactions SET {', '.join(sets)} WHERE txn_id = ?",
                    tuple(params),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"patch_payment: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to patch payment fields on %s", txn_id)
            return False

    async def patch_vat_fields(
        self,
        txn_id: str,
        *,
        tax: str | None = None,
        subtotal: str | None = None,
        tax_breakdown: tuple | list | None = None,
        vendor_tax_id: str | None = None,
        buyer_tax_id: str | None = None,
        reverse_charge: bool | None = None,
    ) -> bool:
        """Non-destructively patch ONLY the VAT columns of a transaction row.

        The backfill primitive: fills missing MOMS/VAT on historical (incl.
        user-VERIFIED) transactions WITHOUT touching total / merchant / date /
        currency / line items / status. Every arg defaults to ``None`` = leave
        unchanged. Works on any status (unlike ``replace_draft_extraction``,
        which is draft-only and replaces the whole row). ``tax_breakdown`` is a
        tuple/list of ``TaxLine`` serialized to JSON here. Returns True iff a
        row was updated.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        sets: list[str] = []
        params: list = []
        if tax is not None:
            sets.append("tax = ?")
            params.append(_normalize_amount(tax))
        if subtotal is not None:
            sets.append("subtotal = ?")
            params.append(_normalize_amount(subtotal) if str(subtotal).strip() else "")
        if tax_breakdown is not None:
            sets.append("tax_breakdown_json = ?")
            params.append(
                json.dumps([asdict(tl) for tl in tax_breakdown], ensure_ascii=False),
            )
        if vendor_tax_id is not None:
            sets.append("vendor_tax_id = ?")
            params.append(vendor_tax_id)
        if buyer_tax_id is not None:
            sets.append("buyer_tax_id = ?")
            params.append(buyer_tax_id)
        if reverse_charge is not None:
            sets.append("reverse_charge = ?")
            params.append(1 if reverse_charge else 0)
        if not sets:
            return True

        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            if tax is not None:
                row["tax"] = _normalize_amount(tax)
            if subtotal is not None:
                row["subtotal"] = _normalize_amount(subtotal) if str(subtotal).strip() else ""
            if tax_breakdown is not None:
                row["tax_breakdown_json"] = json.dumps(
                    [asdict(tl) for tl in tax_breakdown], ensure_ascii=False,
                )
            if vendor_tax_id is not None:
                row["vendor_tax_id"] = vendor_tax_id
            if buyer_tax_id is not None:
                row["buyer_tax_id"] = buyer_tax_id
            if reverse_charge is not None:
                row["reverse_charge"] = 1 if reverse_charge else 0
            return True

        params.append(txn_id)
        try:
            async with self._lock:
                cur = await self._db.execute(
                    f"UPDATE finance_transactions SET {', '.join(sets)} WHERE txn_id = ?",
                    tuple(params),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"patch_vat: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to patch VAT fields on transaction %s", txn_id)
            return False

    async def patch_amount_fields(
        self,
        txn_id: str,
        *,
        total: str | None = None,
        item_id: str | None = None,
        quantity: str | None = None,
        unit_price: str | None = None,
        tax_rate: str | None = None,
        amount: str | None = None,
    ) -> bool:
        """Non-destructively patch ONLY the amount columns of a stored row.

        Sibling of ``patch_vat_fields``, for the fields no other in-place
        method reaches: the transaction ``total`` and one line's ``quantity``
        / ``unit_price`` / ``tax_rate`` / ``amount``. A structured import uses
        it to complete rows it committed earlier WITHOUT retiring them, so
        the categories and projects a person has assigned since stay put.

        Every arg defaults to ``None`` = leave unchanged. The line fields
        need ``item_id``, and that line must belong to ``txn_id`` — a line id
        from another transaction updates nothing. This layer writes what it
        is given: the caller decides WHETHER a value may be written (a fill
        only ever targets a blank). Returns True iff a row changed.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        txn_sets: list[str] = []
        txn_params: list = []
        if total is not None:
            txn_sets.append("total = ?")
            txn_params.append(_normalize_amount(total))
        line: dict[str, str] = {}
        if quantity is not None:
            line["quantity"] = str(quantity)
        if unit_price is not None:
            line["unit_price"] = str(unit_price)
        if tax_rate is not None:
            line["tax_rate"] = str(tax_rate)
        if amount is not None:
            line["amount"] = _normalize_amount(amount)
        if line and not item_id:
            return False
        if not txn_sets and not line:
            return True

        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            changed = False
            if line:
                for item in self._visible(self._mem_items).get(txn_id, []):
                    if item.get("item_id") == item_id:
                        item.update(line)
                        changed = True
                        break
                else:
                    return False
            if total is not None:
                row["total"] = _normalize_amount(total)
                changed = True
            return changed

        try:
            async with self._lock:
                changed = 0
                if line:
                    cur = await self._db.execute(
                        f"UPDATE finance_line_items SET {', '.join(f'{k} = ?' for k in line)} "
                        "WHERE item_id = ? AND txn_id = ?",
                        (*line.values(), item_id, txn_id),
                    )
                    changed += cur.rowcount or 0
                    await cur.close()
                    if not changed:
                        # The line is not this transaction's: write nothing,
                        # the total included, rather than half the patch.
                        await self._db.rollback()
                        return False
                if txn_sets:
                    cur = await self._db.execute(
                        f"UPDATE finance_transactions SET {', '.join(txn_sets)} WHERE txn_id = ?",
                        (*txn_params, txn_id),
                    )
                    changed += cur.rowcount or 0
                    await cur.close()
                await self._db.commit()
            return changed > 0
        except Exception as exc:
            self._last_error = f"patch_amount: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to patch amount fields on transaction %s", txn_id)
            return False

    async def update_source_file(self, txn_id: str, source_file: str) -> bool:
        """Update the ``source_file`` pointer on an existing transaction row.

        Used by the inbox→library migration on startup so historical
        transactions whose original receipt was left in ``finance/inbox/``
        can be re-pointed at the new ``library/`` location after the file
        is moved. Idempotent — re-applying the same value is a no-op.
        """
        self._require_visible()
        if await self.private_receipt(source_file, txn_id=txn_id):
            return False
        if not txn_id:
            return False
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            row["source_file"] = source_file
            return True
        try:
            async with self._lock:
                cur = await self._db.execute(
                    "UPDATE finance_transactions SET source_file = ? "
                    "WHERE txn_id = ?",
                    (source_file, txn_id),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"update_source_file: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to update source_file for %s", txn_id)
            return False

    async def soft_delete_transaction(self, txn_id: str) -> bool:
        """Soft-delete: status flipped to ``archived``. Reversible.

        We never DELETE rows from ``finance_transactions`` in the normal flow.
        Hard delete is exposed only via privacy/forget endpoints (Phase 1.4).
        """
        self._require_visible()
        return await self.update_transaction_status(txn_id, TransactionStatus.ARCHIVED)

    # ────────────────────────────────────────────────────────────────────
    # Duplicate-audit suppressions (Rule 27 — "not a duplicate" is a
    # remembered verdict). Keyed on the audit engine's group id.
    # ────────────────────────────────────────────────────────────────────
    async def add_duplicate_suppression(
        self, group_key: str, member_txn_ids: list[str], note: str = ""
    ) -> bool:
        """Record that the owner judged this group NOT a duplicate."""
        self._require_visible()
        if not group_key:
            return False
        if self.privacy_filtered and (await self._privacy.visible()).hidden.intersection(member_txn_ids or []):
            return False
        row = {
            "group_key": group_key,
            "member_txn_ids": list(member_txn_ids or []),
            "note": note or "",
            "created_at": _now_iso(),
        }
        if self._db is None:
            self._mem_dup_suppressions[group_key] = row
            return True
        try:
            await self._db.execute(
                "INSERT OR REPLACE INTO finance_duplicate_suppressions "
                "(group_key, member_txn_ids, note, created_at) VALUES (?, ?, ?, ?)",
                (group_key, json.dumps(row["member_txn_ids"]), row["note"], row["created_at"]),
            )
            await self._db.commit()
            return True
        except Exception as exc:
            self._last_error = f"add_duplicate_suppression: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to add duplicate suppression")
            return False

    async def remove_duplicate_suppression(self, group_key: str) -> bool:
        """Reverse a suppression (Rule 29 — a remembered verdict stays revisable)."""
        self._require_visible()
        if self._db is None:
            return self._mem_dup_suppressions.pop(group_key, None) is not None
        try:
            cur = await self._db.execute(
                "DELETE FROM finance_duplicate_suppressions WHERE group_key = ?",
                (group_key,),
            )
            await self._db.commit()
            return (cur.rowcount or 0) > 0
        except Exception as exc:
            self._last_error = f"remove_duplicate_suppression: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to remove duplicate suppression")
            return False

    async def list_duplicate_suppressions(self) -> list[dict]:
        """All suppression rows, newest first. Empty list on any failure."""
        self._require_visible()
        hidden = (await self._privacy.visible()).hidden if self.privacy_filtered else set()
        if self._db is None:
            rows = [row for row in self._mem_dup_suppressions.values()
                    if not hidden.intersection(row["member_txn_ids"])]
            return sorted(rows, key=lambda r: r.get("created_at") or "", reverse=True)
        try:
            db = self._db_read or self._db
            cur = await db.execute(
                "SELECT group_key, member_txn_ids, note, created_at "
                "FROM finance_duplicate_suppressions ORDER BY created_at DESC"
            )
            out = []
            for group_key, member_json, note, created_at in await cur.fetchall():
                try:
                    member_ids = json.loads(member_json or "[]")
                except (ValueError, TypeError):
                    member_ids = []
                if hidden and (not member_ids or hidden.intersection(member_ids)):
                    continue
                out.append(
                    {
                        "group_key": group_key,
                        "member_txn_ids": member_ids,
                        "note": note or "",
                        "created_at": created_at or "",
                    }
                )
            return out
        except Exception as exc:
            self._last_error = f"list_duplicate_suppressions: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to list duplicate suppressions")
            return []

    # ────────────────────────────────────────────────────────────────────
    # Duplicate-audit evidence (finance/duplicate_audit.py reads it). Two
    # writers own disjoint columns, so neither can erase the other's facts:
    # set_source_evidence (an import) and set_identity_read (the optical
    # check). Empty arguments leave a stored value alone.
    # ────────────────────────────────────────────────────────────────────
    _SOURCE_EVIDENCE_COLUMNS = ("source_kind", "entered_at", "source_record", "source_item")  # arch:deterministic — column names of finance_txn_evidence
    _IDENTITY_COLUMNS = (  # arch:deterministic — column names of finance_txn_evidence
        "identity_json", "identity_file_hash", "identity_model",
        "identity_read_at", "image_fingerprint",
    )

    async def _upsert_evidence(self, txn_id: str, values: dict[str, str]) -> bool:
        values = {k: v for k, v in values.items() if v not in (None, "")}
        if not txn_id or not values:
            return False
        values["updated_at"] = _now_iso()
        if await self.private_receipt("", txn_id=txn_id):
            return False
        if self._db is None:
            row = self._mem_txn_evidence.setdefault(txn_id, {"txn_id": txn_id})
            row.update(values)
            return True
        cols = list(values)
        try:
            await self._db.execute(
                f"INSERT INTO finance_txn_evidence (txn_id, {', '.join(cols)}) "  # noqa: S608 — column names are this class's own constants
                f"VALUES (?, {', '.join('?' for _ in cols)}) "
                f"ON CONFLICT(txn_id) DO UPDATE SET "
                + ", ".join(f"{c} = excluded.{c}" for c in cols),
                (txn_id, *[values[c] for c in cols]),
            )
            await self._db.commit()
            return True
        except Exception as exc:
            self._last_error = f"_upsert_evidence: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to store duplicate-audit evidence for %s", txn_id)
            return False

    async def set_source_evidence(
        self,
        txn_id: str,
        *,
        source_kind: str = "",
        entered_at: str = "",
        source_record: str = "",
        source_item: str = "",
    ) -> bool:
        """What an import's source says about one ledger row."""
        self._require_visible()
        return await self._upsert_evidence(txn_id, {
            "source_kind": source_kind,
            "entered_at": entered_at,
            "source_record": source_record,
            "source_item": source_item,
        })

    async def set_identity_read(
        self,
        txn_id: str,
        *,
        identity: dict,
        file_hash: str,
        model: str = "",
        fingerprint: str = "",
    ) -> bool:
        """What an optical read of the row's document image found."""
        self._require_visible()
        return await self._upsert_evidence(txn_id, {
            "identity_json": json.dumps(identity or {}, ensure_ascii=False, sort_keys=True),
            "identity_file_hash": file_hash,
            "identity_model": model,
            "identity_read_at": _now_iso(),
            "image_fingerprint": fingerprint,
        })

    async def get_txn_evidence(self, txn_ids: list[str] | None = None) -> dict[str, dict]:
        """Evidence rows keyed by txn_id (all rows when ``txn_ids`` is None),
        with ``identity`` decoded. Empty dict on any failure — the audit then
        runs on its evidence-free rules, never on a partial guess."""
        self._require_visible()
        wanted = set(txn_ids) if txn_ids is not None else None

        def _decode(row: dict) -> dict:
            out = dict(row)
            try:
                out["identity"] = json.loads(out.pop("identity_json", "") or "{}")
            except (ValueError, TypeError):
                out["identity"] = {}
            return out

        if self._db is None:
            return {
                k: _decode(v) for k, v in self._visible(self._mem_txn_evidence).items()
                if wanted is None or k in wanted
            }
        cols = ("txn_id", *self._SOURCE_EVIDENCE_COLUMNS, *self._IDENTITY_COLUMNS, "updated_at")
        try:
            db = self._db_read or self._db
            cur = await db.execute(
                f"SELECT {', '.join(cols)} FROM finance_txn_evidence"  # noqa: S608 — constant column list
            )
            out: dict[str, dict] = {}
            for raw in await cur.fetchall():
                row = dict(zip(cols, raw, strict=True))
                if wanted is not None and row["txn_id"] not in wanted:
                    continue
                out[row["txn_id"]] = _decode(row)
            return out
        except Exception as exc:
            self._last_error = f"get_txn_evidence: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read duplicate-audit evidence")
            return {}

    async def txn_ids_with_flag_prefixes(self, prefixes: list[str]) -> list[str]:
        """Active rows (draft or verified) carrying an audit flag that starts
        with any of ``prefixes`` — the rows the dedup re-check revisits."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        wanted = [p for p in prefixes if p]
        if not wanted:
            return []
        active = (TransactionStatus.VERIFIED.value, TransactionStatus.DRAFT.value)
        if self._db is None:
            out = []
            for txn_id, txn in self._visible(self._mem_txns).items():
                if str(txn.get("status", "")) not in active:
                    continue
                try:
                    flags = json.loads(txn.get("audit_flags_json") or "[]")
                except (TypeError, ValueError):
                    flags = []
                if any(str(f).startswith(p) for f in flags for p in wanted):
                    out.append(txn_id)
            return out
        clause = " OR ".join("audit_flags_json LIKE ?" for _ in wanted)
        try:
            db = self._db_read or self._db
            cur = await db.execute(
                f"SELECT txn_id FROM finance_transactions WHERE status IN (?, ?) AND ({clause})",  # noqa: S608 — placeholders only
                (*active, *[f'%"{p}%' for p in wanted]),
            )
            rows = await cur.fetchall()
            await cur.close()
        except Exception as exc:
            self._last_error = f"txn_ids_with_flag_prefixes: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read flagged rows")
            return []
        return [str(r[0]) for r in rows]

    async def set_audit_flags(self, txn_id: str, flags: list[str]) -> bool:
        """Replace one row's audit flags, and nothing else on the row."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        payload = json.dumps(list(flags), ensure_ascii=False)
        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            row["audit_flags_json"] = payload
            return True
        try:
            cur = await self._db.execute(
                "UPDATE finance_transactions SET audit_flags_json = ? WHERE txn_id = ?",
                (payload, txn_id),
            )
            await self._db.commit()
            return (cur.rowcount or 0) > 0
        except Exception as exc:
            self._last_error = f"set_audit_flags: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to set audit flags for %s", txn_id)
            return False

    async def reopen_transaction(self, txn_id: str) -> bool:
        """Flip a verified or archived row back to ``draft``.

        Reverses an approval so the user can re-edit categories, projects,
        items, or amounts and re-approve. Idempotent: calling on an already-
        draft row returns True without writing. Refuses to reopen a
        ``rejected`` row — those go through approve directly (which already
        accepts draft + rejected as input states).

        Side effect: ``verified_at`` is cleared so the row's audit trail
        accurately reflects the new lifecycle position. The
        ``budget_consumed`` rows for this txn are released (Phase 2 budget
        wiring) so re-approval re-consumes against current budgets — never
        double-counted.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        if self._db is None:
            row = self._visible(self._mem_txns).get(txn_id)
            if row is None:
                return False
            current = row.get("status", "")
            if current not in (
                TransactionStatus.VERIFIED.value,
                TransactionStatus.ARCHIVED.value,
                TransactionStatus.DRAFT.value,
            ):
                return False
            # Release any budget consumption tied to this txn — same as the
            # SQLite path, so re-approval re-consumes against current budgets.
            self._mem_consumed = [
                c for c in self._mem_consumed if c["txn_id"] != txn_id
            ]
            row["status"] = TransactionStatus.DRAFT.value
            row["verified_at"] = ""
            return True

        try:
            async with self._lock:
                cur = await self._db.execute(
                    "SELECT status FROM finance_transactions WHERE txn_id = ?",
                    (txn_id,),
                )
                existing = await cur.fetchone()
                await cur.close()
                if existing is None:
                    return False
                current = existing[0] if existing else ""
                if current not in (
                    TransactionStatus.VERIFIED.value,
                    TransactionStatus.ARCHIVED.value,
                    TransactionStatus.DRAFT.value,
                ):
                    return False
                # Release any budget consumption tied to this txn so re-approval
                # re-consumes against the CURRENT budgets — never double-counted.
                await self._db.execute(
                    "DELETE FROM finance_budget_consumed WHERE txn_id = ?",
                    (txn_id,),
                )
                cur = await self._db.execute(
                    "UPDATE finance_transactions SET status = ?, verified_at = '' "
                    "WHERE txn_id = ?",
                    (TransactionStatus.DRAFT.value, txn_id),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._record_failures += 1
            self._last_error = f"reopen: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to reopen transaction %s", txn_id)
            return False

    # ────────────────────────────────────────────────────────────────────
    # Budgets — Phase 2
    # ────────────────────────────────────────────────────────────────────
    async def upsert_budget(self, budget: Budget) -> str:
        """Create or update a budget row. Returns the budget_id.

        Idempotent on (period, scope_type, scope_slug, category_slug) —
        re-upserting the same scope tuple updates the amount in place
        rather than creating a duplicate row. The user thinks of "the
        groceries budget for May", not "budget #42".
        """

        self._require_visible()
        if not self._initialized:
            await self.initialize()

        if not isinstance(budget, Budget):
            raise TypeError(f"upsert_budget expected Budget, got {type(budget).__name__}")

        now = _now_iso()
        budget_id = budget.budget_id or _new_txn_id()
        amount = _normalize_amount(budget.amount)
        currency = (budget.currency or "").upper()

        if self._db is None:
            # In-memory: scan for matching scope tuple, update if found
            for existing in self._mem_budgets.values():
                if (
                    existing["period"] == budget.period
                    and existing["scope_type"] == budget.scope_type
                    and existing["scope_slug"] == budget.scope_slug
                    and existing["category_slug"] == budget.category_slug
                ):
                    existing["amount"] = amount
                    existing["currency"] = currency
                    existing["notes"] = budget.notes
                    existing["updated_at"] = now
                    return existing["budget_id"]
            self._mem_budgets[budget_id] = {
                "budget_id": budget_id,
                "period": budget.period,
                "scope_type": budget.scope_type,
                "scope_slug": budget.scope_slug,
                "category_slug": budget.category_slug,
                "amount": amount,
                "currency": currency,
                "notes": budget.notes,
                "created_at": budget.created_at or now,
                "updated_at": now,
            }
            return budget_id

        try:
            async with self._lock:
                # Try to find an existing row with the same scope tuple
                cur = await self._db.execute(
                    "SELECT budget_id FROM finance_budgets "
                    "WHERE period = ? AND scope_type = ? AND scope_slug = ? "
                    "AND category_slug = ?",
                    (
                        budget.period,
                        budget.scope_type,
                        budget.scope_slug,
                        budget.category_slug,
                    ),
                )
                row = await cur.fetchone()
                await cur.close()
                if row:
                    existing_id = row[0]
                    await self._db.execute(
                        "UPDATE finance_budgets SET amount = ?, currency = ?, "
                        "notes = ?, updated_at = ? WHERE budget_id = ?",
                        (amount, currency, budget.notes, now, existing_id),
                    )
                    await self._db.commit()
                    return existing_id
                await self._db.execute(
                    "INSERT INTO finance_budgets ("
                    "budget_id, period, scope_type, scope_slug, category_slug, "
                    "amount, currency, notes, created_at, updated_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        budget_id,
                        budget.period,
                        budget.scope_type,
                        budget.scope_slug,
                        budget.category_slug,
                        amount,
                        currency,
                        budget.notes,
                        budget.created_at or now,
                        now,
                    ),
                )
                await self._db.commit()
            return budget_id
        except Exception as exc:
            self._record_failures += 1
            self._last_error = f"upsert_budget: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to upsert budget %s", budget_id)
            return ""

    async def get_budget(self, budget_id: str) -> Budget | None:
        """Fetch one budget by id, or None if not found."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            row = self._mem_budgets.get(budget_id)
            if row is None:
                return None
            return Budget(**{k: v for k, v in row.items() if k != "_unused"})
        try:
            # P2.2: pure SELECT — read-replica path.
            cur = await self._db_read.execute(
                "SELECT * FROM finance_budgets WHERE budget_id = ?",
                (budget_id,),
            )
            cur.row_factory = _dict_row_factory
            row = await cur.fetchone()
            await cur.close()
            if row is None:
                return None
            return Budget(
                budget_id=row.get("budget_id", ""),
                period=row.get("period", ""),
                scope_type=row.get("scope_type", ""),
                scope_slug=row.get("scope_slug", "") or "",
                category_slug=row.get("category_slug", "") or "",
                amount=row.get("amount", "0.00") or "0.00",
                currency=row.get("currency", "") or "",
                notes=row.get("notes", "") or "",
                created_at=row.get("created_at", "") or "",
                updated_at=row.get("updated_at", "") or "",
            )
        except Exception as exc:
            self._last_error = f"get_budget: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to get budget %s", budget_id)
            return None

    async def list_budgets(
        self,
        *,
        period: str = "",
        scope_type: str = "",
        scope_slug: str = "",
        category_slug: str = "",
    ) -> list[Budget]:
        """List budgets, optionally filtered. Returns newest-first."""
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        def _row_to_budget(row: dict) -> Budget:
            return Budget(
                budget_id=row.get("budget_id", ""),
                period=row.get("period", ""),
                scope_type=row.get("scope_type", ""),
                scope_slug=row.get("scope_slug", "") or "",
                category_slug=row.get("category_slug", "") or "",
                amount=row.get("amount", "0.00") or "0.00",
                currency=row.get("currency", "") or "",
                notes=row.get("notes", "") or "",
                created_at=row.get("created_at", "") or "",
                updated_at=row.get("updated_at", "") or "",
            )

        if self._db is None:
            rows = list(self._mem_budgets.values())
            if period:
                rows = [r for r in rows if r["period"] == period]
            if scope_type:
                rows = [r for r in rows if r["scope_type"] == scope_type]
            if scope_slug:
                rows = [r for r in rows if r["scope_slug"] == scope_slug]
            if category_slug:
                rows = [r for r in rows if r["category_slug"] == category_slug]
            rows.sort(key=lambda r: r.get("created_at", ""), reverse=True)
            return [_row_to_budget(r) for r in rows]

        clauses: list[str] = []
        params: list = []
        if period:
            clauses.append("period = ?")
            params.append(period)
        if scope_type:
            clauses.append("scope_type = ?")
            params.append(scope_type)
        if scope_slug:
            clauses.append("scope_slug = ?")
            params.append(scope_slug)
        if category_slug:
            clauses.append("category_slug = ?")
            params.append(category_slug)
        where = " AND ".join(clauses) if clauses else "1=1"
        sql = f"SELECT * FROM finance_budgets WHERE {where} ORDER BY created_at DESC"
        try:
            # P2.2: pure SELECT — read-replica path.
            cur = await self._db_read.execute(sql, tuple(params))
            cur.row_factory = _dict_row_factory
            rows = await cur.fetchall()
            await cur.close()
            return [_row_to_budget(r) for r in rows]
        except Exception as exc:
            self._last_error = f"list_budgets: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to list budgets")
            return []

    async def delete_budget(self, budget_id: str) -> bool:
        """Hard-delete a budget. Cleans up ``finance_budget_consumed`` rows.

        We explicitly DELETE the consumption rows rather than relying on
        ``ON DELETE CASCADE`` because SQLite's foreign-key enforcement is
        per-connection (``PRAGMA foreign_keys=ON``) and not on by default.
        Cleaning up here makes the behaviour independent of PRAGMA state.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            if budget_id not in self._mem_budgets:
                return False
            del self._mem_budgets[budget_id]
            self._mem_consumed = [
                c for c in self._mem_consumed if c["budget_id"] != budget_id
            ]
            return True
        try:
            async with self._lock:
                # Explicit cascade — see docstring.
                await self._db.execute(
                    "DELETE FROM finance_budget_consumed WHERE budget_id = ?",
                    (budget_id,),
                )
                cur = await self._db.execute(
                    "DELETE FROM finance_budgets WHERE budget_id = ?",
                    (budget_id,),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return rowcount > 0
        except Exception as exc:
            self._last_error = f"delete_budget: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to delete budget %s", budget_id)
            return False

    async def consume_budget(self, txn_id: str) -> dict:
        """Apply a verified transaction's spend against matching budgets.

        Idempotent on (budget_id, txn_id) — re-running for the same txn
        skips already-consumed rows. Called automatically when the approve
        endpoint flips a draft to verified.

        Matching rules per budget row:
          - ``period`` window includes the transaction's ``txn_date``
            (e.g. budget period "2026-04" matches txn_dates "2026-04-01" .. "2026-04-30";
            "monthly" rolls forward to the txn's calendar month).
          - ``scope_type=global`` matches every transaction.
          - ``scope_type=project`` matches when ``txn.project_slug == budget.scope_slug``
            OR any line item's ``project_slug`` matches.
          - ``scope_type=category`` matches when any line item's
            ``category_slug == budget.category_slug``.
          - When BOTH ``scope_slug`` AND ``category_slug`` are set on a
            budget (e.g. "AI infra spend on Phoenix"), both must match.

        Currency: if the budget currency != txn currency, the row is SKIPPED
        (Phase 2 stays single-currency per budget; FX conversion is Phase 2.2).
        Returns a summary dict with the consumed budget ids and amounts.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()

        txn = await self.get_transaction(txn_id)
        if txn is None or txn.status != TransactionStatus.VERIFIED:
            return {"consumed": [], "skipped": []}

        # Find every budget that matches this txn.
        all_budgets = await self.list_budgets()
        consumed: list[dict] = []
        skipped: list[dict] = []
        ts = _now_iso()
        for budget in all_budgets:
            match_reason = _budget_matches_txn(budget, txn)
            if not match_reason:
                continue
            # Currency mismatch — skip rather than fabricate FX.
            if budget.currency and budget.currency.upper() != txn.currency.upper():
                skipped.append({
                    "budget_id": budget.budget_id,
                    "reason": "currency_mismatch",
                })
                continue
            # Compute the share that applies to THIS budget.
            applied_amount = _budget_applied_amount(budget, txn, match_reason)
            if applied_amount == "0.00":
                continue
            # Idempotent insert — primary key (budget_id, txn_id).
            if self._db is None:
                already = any(
                    c["budget_id"] == budget.budget_id and c["txn_id"] == txn_id
                    for c in self._mem_consumed
                )
                if already:
                    continue
                self._mem_consumed.append({
                    "budget_id": budget.budget_id,
                    "txn_id": txn_id,
                    "amount": applied_amount,
                    "currency": txn.currency.upper(),
                    "ts": ts,
                })
                consumed.append({
                    "budget_id": budget.budget_id,
                    "amount": applied_amount,
                })
                continue
            try:
                async with self._lock:
                    await self._db.execute(
                        "INSERT OR IGNORE INTO finance_budget_consumed ("
                        "budget_id, txn_id, amount, currency, ts"
                        ") VALUES (?, ?, ?, ?, ?)",
                        (
                            budget.budget_id,
                            txn_id,
                            applied_amount,
                            txn.currency.upper(),
                            ts,
                        ),
                    )
                    await self._db.commit()
                consumed.append({
                    "budget_id": budget.budget_id,
                    "amount": applied_amount,
                })
            except Exception as exc:
                self._last_error = f"consume: {type(exc).__name__}: {exc}"
                self._last_error_ts = _now_iso()
                log.exception("Failed to consume budget %s for %s", budget.budget_id, txn_id)
        return {"consumed": consumed, "skipped": skipped}

    async def get_budget_consumption(self, budget_id: str) -> dict:
        """Sum consumption against a budget, plus the contributing txn ids.

        Returns ``{spent: "decimal", currency: "USD", txn_count: N,
        txn_ids: [...]}``. Spent is a decimal string for parity with
        Transaction.total. Empty dict shape on missing budget.
        """
        self._require_visible()
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            visible = self._visible(self._mem_txns)
            rows = [c for c in self._mem_consumed if c["budget_id"] == budget_id
                    and (not self.privacy_filtered or c["txn_id"] in visible)]
            if not rows:
                return {"spent": "0.00", "currency": "", "txn_count": 0, "txn_ids": []}
            currency = rows[0].get("currency", "")
            total = sum(Decimal(r["amount"]) for r in rows)
            return {
                "spent": f"{total:.2f}",
                "currency": currency,
                "txn_count": len(rows),
                "txn_ids": [r["txn_id"] for r in rows],
            }
        try:
            # P2.2: pure SELECT — read-replica path.
            cur = await self._db_read.execute(
                "SELECT amount, currency, txn_id FROM finance_budget_consumed "
                "WHERE budget_id = ?",
                (budget_id,),
            )
            cur.row_factory = _dict_row_factory
            rows = await cur.fetchall()
            await cur.close()
            if not rows:
                return {"spent": "0.00", "currency": "", "txn_count": 0, "txn_ids": []}
            currency = rows[0].get("currency", "") or ""
            total = sum(Decimal(r.get("amount") or "0.00") for r in rows)
            return {
                "spent": f"{total:.2f}",
                "currency": currency,
                "txn_count": len(rows),
                "txn_ids": [r.get("txn_id", "") for r in rows],
            }
        except Exception as exc:
            self._last_error = f"get_budget_consumption: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to read consumption for budget %s", budget_id)
            return {"spent": "0.00", "currency": "", "txn_count": 0, "txn_ids": []}

    async def release_budget_consumption(self, txn_id: str) -> int:
        """Release every budget_consumed row for a transaction.

        Used by reopen and reject flows so re-approval re-consumes against
        current budgets. Returns the count of released rows.
        """
        self._require_visible()
        if await self.private_receipt("", txn_id=txn_id):
            return 0
        if not self._initialized:
            await self.initialize()
        if self._db is None:
            before = len(self._mem_consumed)
            self._mem_consumed = [
                c for c in self._mem_consumed if c["txn_id"] != txn_id
            ]
            return before - len(self._mem_consumed)
        try:
            async with self._lock:
                cur = await self._db.execute(
                    "DELETE FROM finance_budget_consumed WHERE txn_id = ?",
                    (txn_id,),
                )
                rowcount = cur.rowcount
                await cur.close()
                await self._db.commit()
            return max(0, rowcount or 0)
        except Exception as exc:
            self._last_error = f"release: {type(exc).__name__}: {exc}"
            self._last_error_ts = _now_iso()
            log.exception("Failed to release consumption for %s", txn_id)
            return 0

    # ────────────────────────────────────────────────────────────────────
    # Health
    # ────────────────────────────────────────────────────────────────────
    def health(self) -> dict:
        """Self-report counters. Surfaced in the dashboard alongside DecisionLogger."""
        return {
            "backend": "sqlite" if self._db is not None else "fallback",
            "initialized": self._initialized,
            "record_attempts": self._record_attempts,
            "record_failures": self._record_failures,
            "failure_rate": (
                self._record_failures / self._record_attempts
                if self._record_attempts
                else 0.0
            ),
            "last_error": self._last_error,
            "last_error_ts": self._last_error_ts,
        }

    # ────────────────────────────────────────────────────────────────────
    # Helpers
    # ────────────────────────────────────────────────────────────────────
    @staticmethod
    def _row_to_transaction(row: dict, item_rows: list[dict]) -> Transaction:
        try:
            status = TransactionStatus(row.get("status") or "verified")
        except ValueError:
            status = TransactionStatus.VERIFIED
        items = tuple(
            LineItem(
                item_id=ir.get("item_id", ""),
                description=ir.get("description", ""),
                quantity=ir.get("quantity", "") or "",
                unit_price=ir.get("unit_price", "") or "",
                amount=ir.get("amount", "0.00") or "0.00",
                category_slug=ir.get("category_slug", "") or "",
                project_slug=ir.get("project_slug", "") or "",
                tax_deductible=bool(ir.get("tax_deductible", 0)),
                notes=ir.get("notes", "") or "",
                item_code=ir.get("item_code", "") or "",
                discount=ir.get("discount", "") or "",
                tax_rate=ir.get("tax_rate", "") or "",
                category_source=ir.get("category_source", "") or "",
                project_source=ir.get("project_source", "") or "",
                annotation=ir.get("annotation", "") or "",
                annotation_note=ir.get("annotation_note", "") or "",
                annotation_resolution=ir.get("annotation_resolution", "") or "",
            )
            for ir in sorted(item_rows, key=lambda r: r.get("position", 0))
        )
        # Decode tax_breakdown JSON column. Pre-1.5 rows have either
        # NULL or empty string; both round-trip to an empty tuple.
        try:
            raw_breakdown = row.get("tax_breakdown_json") or "[]"
            decoded = json.loads(raw_breakdown) if isinstance(raw_breakdown, str) else []
            if not isinstance(decoded, list):
                decoded = []
            tax_breakdown = tuple(
                TaxLine(
                    rate=str(tl.get("rate", "")),
                    amount=str(tl.get("amount", "")),
                    taxable_base=str(tl.get("taxable_base", "")),
                )
                for tl in decoded
                if isinstance(tl, dict)
            )
        except (json.JSONDecodeError, TypeError, AttributeError):
            tax_breakdown = ()
        return Transaction(
            txn_id=row["txn_id"],
            txn_date=row.get("txn_date", ""),
            merchant_slug=row.get("merchant_slug", "") or "",
            currency=row.get("currency", "") or "",
            total=row.get("total", "0.00") or "0.00",
            tax=row.get("tax", "0.00") or "0.00",
            project_slug=row.get("project_slug", "") or "",
            status=status,
            items=items,
            payment_method=row.get("payment_method", "") or "",
            source_file=row.get("source_file", "") or "",
            content_hash=row.get("content_hash", "") or "",
            correlation_id=row.get("correlation_id", "") or "",
            notes=row.get("notes", "") or "",
            created_at=row.get("created_at", "") or "",
            verified_at=row.get("verified_at", "") or "",
            receipt_number=row.get("receipt_number", "") or "",
            document_type=row.get("document_type", "") or "",
            subtotal=row.get("subtotal", "") or "",
            vendor_tax_id=row.get("vendor_tax_id", "") or "",
            vendor_address=row.get("vendor_address", "") or "",
            due_date=row.get("due_date", "") or "",
            discount_total=row.get("discount_total", "") or "",
            discount_description=row.get("discount_description", "") or "",
            tip=row.get("tip", "") or "",
            rounding=row.get("rounding", "") or "",
            tax_breakdown=tax_breakdown,
            buyer_tax_id=row.get("buyer_tax_id", "") or "",
            reverse_charge=bool(row.get("reverse_charge", 0)),
            project_source=row.get("project_source", "") or "",
            merchant_source=row.get("merchant_source", "") or "",
            spend_kind=row.get("spend_kind", "") or "",
            audit_flags=_decode_audit_flags(row.get("audit_flags_json")),
            # Phase 2.2 — settlement state. An unrecognised stored value falls
            # back to UNKNOWN rather than raising: a row written by a newer
            # version must stay readable, and "we don't know" is the one answer
            # that is never a lie about the user's money.
            payment_status=_decode_payment_status(row.get("payment_status")),
            payment_status_source=row.get("payment_status_source", "") or "",
            paid_date=row.get("paid_date", "") or "",
            paid_amount=row.get("paid_amount", "") or "",
            reconciled=bool(row.get("reconciled", 0)),
            reconciled_date=row.get("reconciled_date", "") or "",
            reimbursable=bool(row.get("reimbursable", 0)),
            reimbursed=bool(row.get("reimbursed", 0)),
            tags=_decode_audit_flags(row.get("tags_json")),
            # Money-flow direction — unknown stored value reads as expense
            # (see normalize_txn_type: that is what every pre-axis row was).
            txn_type=normalize_txn_type(row.get("txn_type")),
            extraction_model=row.get("extraction_model", "") or "",
        )


def _decode_payment_status(value: object) -> PaymentStatus:
    """Stored string → ``PaymentStatus``, never raising on an unknown value."""
    try:
        return PaymentStatus(str(value or ""))
    except ValueError:
        log.debug("unrecognised payment_status %r — treating as unknown", value)
        return PaymentStatus.UNKNOWN


def _dict_row_factory(cursor, row):
    """Convert aiosqlite tuple rows to dicts. Local to avoid global config."""
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def _period_includes_date(period: str, txn_date: str) -> bool:
    """Return True iff ``txn_date`` (YYYY-MM-DD) falls inside ``period``.

    Recognized forms:
      - ``"YYYY-MM"``          → that calendar month
      - ``"YYYY-Qn"``          → that calendar quarter (n in 1..4)
      - ``"YYYY"``             → that calendar year
      - ``"monthly"``          → the txn's own calendar month (always matches)
      - ``"quarterly"``        → the txn's own calendar quarter (always matches)
      - ``"yearly"``           → the txn's own calendar year (always matches)
      - ``"all"``              → all-time sentinel: every transaction,
                                  INCLUDING undated ones. Used by the
                                  dashboard's default view so a user's full
                                  history is visible without a date filter.
                                  Checked before the date: an undated row
                                  (bulk imports often leave ``txn_date``
                                  blank) belongs to all of time, and
                                  dropping it made "All time" totals smaller
                                  than the ledger they summarise.

    Every other form needs a date to place the transaction, so an undated one
    matches none of them. An empty, unknown or malformed period returns False
    — never silently match every txn (the user can't reason about a budget
    that fires on everything by accident). Budgets never use ``"all"``.
    """
    if not period:
        return False
    period = period.strip()
    if period == "all":
        return True   # all-time sentinel, dated or not
    if not txn_date:
        return False
    if period in ("monthly", "quarterly", "yearly"):
        return True   # rolling — always applicable to the current txn
    # Calendar-quarter form: "YYYY-Qn"
    if len(period) == 7 and period[4] == "-" and period[5] == "Q":
        try:
            year = int(period[0:4])
            qnum = int(period[6])
        except ValueError:
            return False
        if qnum < 1 or qnum > 4:
            return False
        try:
            txn_year = int(txn_date[0:4])
            txn_month = int(txn_date[5:7])
        except (ValueError, IndexError):
            return False
        if txn_year != year:
            return False
        first = (qnum - 1) * 3 + 1
        return first <= txn_month <= first + 2
    # Calendar-year form: "YYYY"
    if len(period) == 4 and period.isdigit():
        return txn_date.startswith(period + "-")
    # Calendar-month form: "YYYY-MM"
    if len(period) == 7 and period[4] == "-":
        return txn_date.startswith(period + "-")
    return False


def _budget_matches_txn(budget, txn) -> str:
    """Return a non-empty match-reason string when ``budget`` applies to ``txn``.

    Empty string = no match. Reasons (used by ``_budget_applied_amount``
    to decide what slice of the txn to apply):
      ``"global"``         — global scope, txn-level total applies
      ``"project_txn"``    — project scope matches via txn.project_slug
      ``"project_item"``   — project scope matches via at least one line item
      ``"category"``       — category scope matches via line items
      ``"project_category"`` — both scope and category filter match
    """
    if not _period_includes_date(budget.period, txn.txn_date):
        return ""
    scope = budget.scope_type or ""
    category = budget.category_slug or ""
    if scope == "global":
        if category:
            for item in (txn.items or ()):
                if (item.category_slug or "") == category:
                    return "category"
            return ""
        return "global"
    if scope == "project":
        proj = budget.scope_slug or ""
        # txn-level project match
        txn_match = (txn.project_slug or "") == proj
        # any line item matches
        item_match = any(
            (item.project_slug or "") == proj
            for item in (txn.items or ())
        )
        if not (txn_match or item_match):
            return ""
        if category:
            # Both scope AND category must match — narrow filter
            for item in (txn.items or ()):
                if (
                    (item.category_slug or "") == category
                    and ((item.project_slug or "") == proj
                         or (txn.project_slug or "") == proj)
                ):
                    return "project_category"
            return ""
        if txn_match:
            return "project_txn"
        return "project_item"
    if scope == "category":
        if not category:
            return ""
        for item in (txn.items or ()):
            if (item.category_slug or "") == category:
                return "category"
        return ""
    return ""


def _budget_applied_amount(budget, txn, reason: str) -> str:
    """Compute how much of ``txn`` should be applied to ``budget``.

    For global / project_txn matches: the full transaction total.
    For per-item matches (category / project_item / project_category):
    sum of the matching line items' amounts. Returns a canonical decimal
    string. Returns ``"0.00"`` for unrecognized reasons.

    Currency conversion is OUT OF SCOPE here — the caller (consume_budget)
    skips currency-mismatched budgets entirely. This keeps the math
    predictable.
    """
    if reason in ("global", "project_txn"):
        return _normalize_amount(txn.total)
    if reason in ("category", "project_item", "project_category"):
        category = (budget.category_slug or "")
        proj = (budget.scope_slug or "")
        total = Decimal("0.00")
        for item in (txn.items or ()):
            keep = False
            if reason == "category":
                keep = (item.category_slug or "") == category
            elif reason == "project_item":
                keep = (item.project_slug or "") == proj
            elif reason == "project_category":
                keep = (
                    (item.category_slug or "") == category
                    and ((item.project_slug or "") == proj
                         or (txn.project_slug or "") == proj)
                )
            if keep:
                try:
                    total += Decimal(_normalize_amount(item.amount))
                except (InvalidOperation, ArithmeticError):
                    continue
        return f"{total:.2f}"
    return "0.00"


def _decode_audit_flags(raw: object) -> tuple[str, ...]:
    """Decode the ``audit_flags_json`` column into a string tuple.

    Pre-Phase-2 rows have either NULL or empty string; both round-trip to
    an empty tuple. Malformed JSON is treated as no flags (the on-disk
    markdown carries the canonical audit trail).
    """
    if not raw:
        return ()
    try:
        decoded = json.loads(raw) if isinstance(raw, str) else []
    except (json.JSONDecodeError, TypeError):
        return ()
    if not isinstance(decoded, list):
        return ()
    return tuple(str(x) for x in decoded if isinstance(x, str))


# Re-export the canonical helper for tests / future modules.
__all__ = ["FinanceLedger", "_normalize_amount", "_new_txn_id"]
