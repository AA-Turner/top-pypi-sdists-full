"""Finance dataclasses — pure value types, no I/O.

These are the canonical shapes that flow through ingest → ledger → reports.
Wire-format (JSON, SQLite, markdown frontmatter) is converted at the boundaries
in ``ledger.py`` and ``ingest.py`` — keep this module dependency-free so it
can be imported from tests without spinning up the full subsystem.

Design notes:

- **Amounts as strings.** ``Decimal`` doesn't survive a JSON round-trip cleanly
  and ``float`` loses precision after a few thousand additions. Every amount
  field is a string in canonical form (``"42.50"``, never ``"42.5"`` or
  ``"42,50"``). Helpers in ``infra/money.py`` handle parsing/formatting; this
  module just stores the canonical string.
- **Currency as ISO 4217.** Three-letter uppercase code (``"USD"``, ``"SEK"``,
  ``"EUR"``). No symbols, no localized names. Rejected at validation time.
- **Dates as ISO ``YYYY-MM-DD``.** Time component dropped — receipts don't
  have meaningful sub-day precision and storing a TZ would be misleading.
- **Slugs are ASCII**, sanitised by ``_slugify()`` in ``merchants.py``. Display
  names live in ``canonical_name`` / ``description`` and may carry any script.
- **Status is closed enum.** Adding a status value is a schema migration —
  every consumer would have to handle it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class TransactionStatus(str, Enum):
    """Lifecycle of a transaction record.

    ``draft``        — extracted from a receipt, waiting for user approval
    ``verified``     — user approved; canonical ledger entry, decrements budget
    ``rejected``     — user rejected; archived for audit but does NOT consume budget
    ``superseded``   — replaced by a corrected entry; old row kept for audit
    ``archived``     — soft-deleted; preserved in archived/ but excluded from queries
    """

    DRAFT = "draft"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"
    ARCHIVED = "archived"


class PaymentStatus(str, Enum):
    """Whether the MONEY moved — a different axis from ``TransactionStatus``.

    ``TransactionStatus`` tracks the RECORD (is this entry trustworthy yet?).
    This tracks the OBLIGATION (do I still owe it?). A verified invoice can be
    unpaid; a draft can already be paid at the till. Conflating them is why an
    "approved" ledger cannot answer "what do I still owe".

    ``unknown``        — not asserted. The DEFAULT, and deliberately so: every
                         pre-existing row is unknown, and guessing "paid" for
                         them would fabricate a fact about the user's money
                         (Rule 16). Renders as "—", never as a claim.
    ``unpaid``         — owed. With a ``due_date`` in the past this reads as
                         OVERDUE, which is COMPUTED, never stored (a stored
                         overdue flag is wrong the day after it is written).
    ``paid``           — settled in full; ``paid_date`` says when.
    ``partially_paid`` — ``paid_amount`` settled so far, remainder owed.
    ``refunded``       — money came back; the row stays for the audit trail.
    """

    UNKNOWN = ""
    UNPAID = "unpaid"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    REFUNDED = "refunded"


def is_overdue(
    payment_status: PaymentStatus | str,
    due_date: str,
    *,
    today: str,
) -> bool:
    """Whether an obligation is past its due date. COMPUTED, never stored.

    Deliberately a function, not a field: an ``overdue`` column is correct on
    the day it is written and wrong every day after, and the resulting badge
    would be exactly the kind of confidently-stale number Rule 20 exists to
    prevent. ``today`` is passed in so callers stay testable and so nothing
    here reads the clock behind the caller's back.

    Unknown payment status is NOT overdue — it is unknown, and rendering a
    demand for money we never established is owed is worse than saying nothing.
    """
    status = (
        payment_status.value
        if isinstance(payment_status, PaymentStatus)
        else str(payment_status or "")
    )
    if status not in (PaymentStatus.UNPAID.value, PaymentStatus.PARTIALLY_PAID.value):
        return False
    due = (due_date or "").strip()
    return bool(due) and due < today


# ── Transaction money-flow types (2026-08-04) ─────────────────────────
# Structural closed vocabulary (like PaymentStatus): aggregation semantics
# depend on these exact values, so adding one is a code change by design.
#   expense      — consumption spend. Counts in every spend aggregate.
#   income       — money IN (salary, sale, refund-as-income). Never spend.
#   transfer     — your own money moving between your own pockets.
#                  Excluded from spend AND cash flow (it is neither).
#   loan_payment — debt service. An OUTFLOW in cash-flow views, but NOT
#                  consumption spend (a mortgage payment is not "spending
#                  22M SEK" — the exact headline lie this axis exists to fix).
TXN_TYPE_EXPENSE = "expense"
TXN_TYPE_INCOME = "income"
TXN_TYPE_TRANSFER = "transfer"
TXN_TYPE_LOAN_PAYMENT = "loan_payment"
TXN_TYPES = (
    TXN_TYPE_EXPENSE,
    TXN_TYPE_INCOME,
    TXN_TYPE_TRANSFER,
    TXN_TYPE_LOAN_PAYMENT,
)


def normalize_txn_type(value: str | None) -> str:
    """Coerce a stored/incoming value to the vocabulary.

    Unknown or empty → ``expense``: every row written before this axis
    existed IS an expense, and a row written by a newer version must stay
    readable (same fallback philosophy as PaymentStatus.UNKNOWN — except
    here the honest default is the one every historical row actually was).
    """
    v = (value or "").strip().lower()
    return v if v in TXN_TYPES else TXN_TYPE_EXPENSE


def is_spend_type(txn_type: str | None) -> bool:
    """Does this row count as CONSUMPTION SPEND? (The spend aggregates,
    category/merchant breakdowns, budgets, recurring, anomalies.)"""
    return normalize_txn_type(txn_type) == TXN_TYPE_EXPENSE


def is_outflow_type(txn_type: str | None) -> bool:
    """Does money LEAVE in this row? (Cash-flow views: expense + debt
    service. Transfers move nothing in or out of your world.)"""
    return normalize_txn_type(txn_type) in (TXN_TYPE_EXPENSE, TXN_TYPE_LOAN_PAYMENT)


def is_income_type(txn_type: str | None) -> bool:
    """Does money ARRIVE in this row?"""
    return normalize_txn_type(txn_type) == TXN_TYPE_INCOME


# ── Capital vs operating spend (2026-08-05) ──────────────────────────
# A SECOND axis, orthogonal to txn_type. txn_type says which direction the
# money moved; this says whether an outflow was consumption or an asset.
# Both are needed: a 4.55M property purchase is unambiguously `expense` —
# money left, for something bought — and putting it in the same total as
# groceries makes "what do I spend per year" unanswerable. Measured on this
# vault: of 13.66M SEK of spend, 9.24M is capital and 4.05M is operating.
#
# The user's own accounting source already made this distinction; it was
# imported into a free-text note and therefore invisible to every report.
#
#   ""           unknown / not asserted. The honest default for every row
#                written before the axis, and for receipts nobody has ruled
#                on — NOT "operating", which would silently claim that a
#                boat engine was consumption.
#   "operating"  consumption. Recurs, and belongs in a spending average.
#   "capital"    an asset acquired or improved. Real money, but a one-off
#                that distorts any per-year spend figure it lands in.
SPEND_KIND_OPERATING = "operating"
SPEND_KIND_CAPITAL = "capital"
SPEND_KINDS = (  # arch:deterministic — accounting vocabulary, not content strategy
    SPEND_KIND_OPERATING,
    SPEND_KIND_CAPITAL,
)


def normalize_spend_kind(value: str | None) -> str:
    """Coerce to the vocabulary; anything unrecognised becomes ``""``.

    Same reasoning as ``normalize_merchant_source`` and the opposite of
    ``normalize_txn_type``: there is no honest default. A row nobody has
    classified is unknown, and guessing "operating" would put a house in a
    grocery average.
    """
    v = (value or "").strip().lower()
    return v if v in SPEND_KINDS else ""


def is_capital(spend_kind: str | None) -> bool:
    """True only when explicitly classified capital. Unknown is not capital
    and not operating — callers that need to exclude capital must decide
    what to do with unknown rather than have it decided for them."""
    return normalize_spend_kind(spend_kind) == SPEND_KIND_CAPITAL


# ── Merchant provenance (2026-08-05) ─────────────────────────────────
# WHERE the merchant on a transaction came from. Categories and projects
# have carried this since Phase 2 and the UI badges it ("as you filed it",
# "you (overrode)"); the merchant had nothing, so a slug a matcher GUESSED
# from history was stored and displayed identically to one read out of the
# user's own records. Measured on this vault when the axis was added: 2,999
# merchants came from the import's own organisation field and 1,629 did not
# — and no one could tell which was which.
#
#   ""             unknown, or the row has no merchant at all
#   "imported"     carried from a structured import's own merchant field
#   "extracted"    read off the document by the receipt-ingest pass
#   "suggested"    the merchant matcher inferred it from prior history
#   "not_in_source" backfill-only: PROVEN absent from the import source,
#                  mechanism unrecorded. It is deliberately not "suggested":
#                  the matcher is the documented cause but nothing was
#                  written down per row, and naming a mechanism we cannot
#                  evidence is the fabrication Rule 16 forbids.
#   "user"         a person set it by hand
#   "none_recorded" there IS no merchant to find, and that is settled. The
#                  row keeps its placeholder slug — the merchant really is
#                  unspecified — but the blank is now an ANSWER rather than
#                  an open task, so cleanup surfaces stop counting it.
#
# Why the last one has to exist. Every other value describes where a merchant
# came from; this one records that the question was asked and closed. Without
# it a decided blank and an untouched blank are the same row, so the only
# way to finish a transaction whose seller was never written down anywhere is
# to invent one. Measured on this vault: of 720 rows with no merchant, 518
# carry a description of the PRODUCT and nothing else ("Makadam 8-16 1 lass",
# "Rensvajer diam 9mm 10m") and the import's own source marks them
# `_Unspecified` too. There is nothing to recover; there is only a question
# to close. Rule 27(c) — the negative answer must be representable.
MERCHANT_SOURCE_IMPORTED = "imported"
MERCHANT_SOURCE_EXTRACTED = "extracted"
MERCHANT_SOURCE_SUGGESTED = "suggested"
MERCHANT_SOURCE_NOT_IN_SOURCE = "not_in_source"
MERCHANT_SOURCE_USER = "user"
MERCHANT_SOURCE_NONE_RECORDED = "none_recorded"
MERCHANT_SOURCES = (  # arch:deterministic — provenance vocabulary, not strategy
    MERCHANT_SOURCE_IMPORTED,
    MERCHANT_SOURCE_EXTRACTED,
    MERCHANT_SOURCE_SUGGESTED,
    MERCHANT_SOURCE_NOT_IN_SOURCE,
    MERCHANT_SOURCE_USER,
    MERCHANT_SOURCE_NONE_RECORDED,
)

# Money-flow types where a "merchant" is the wrong concept. Salary from an
# employer, a mortgage instalment and a transfer between the user's own
# accounts all have a COUNTERPARTY, not a seller — so a cleanup surface that
# counts them as missing a merchant is asking the user to name the shop they
# bought their own salary from. 130 of this vault's 720 blank-merchant rows
# are these. They stay assignable; they are just not nagged about.
MERCHANT_LESS_TXN_TYPES = (  # arch:deterministic — derived from TXN_TYPES
    TXN_TYPE_INCOME,
    TXN_TYPE_TRANSFER,
    TXN_TYPE_LOAN_PAYMENT,
)


def expects_merchant(txn_type: str | None) -> bool:
    """Is a merchant a meaningful thing to ask for on this row?

    THE shared predicate: the banner count, the cleanup dialog's population
    and the API's ``needs_merchant`` filter all read it, so a row can never
    be nagged about in one place and excluded in another.
    """
    return normalize_txn_type(txn_type) not in MERCHANT_LESS_TXN_TYPES


def normalize_merchant_source(value: str | None) -> str:
    """Coerce to the vocabulary; anything unrecognised becomes ``""``.

    Unlike ``normalize_txn_type`` there is NO honest default here. Every
    historical row predates the axis, and the whole point is to separate
    "we know where this came from" from "we do not" — so an unknown value
    must read as unknown, never as a provenance claim nobody made.
    """
    v = (value or "").strip().lower()
    return v if v in MERCHANT_SOURCES else ""


# Line-item category provenance. ``user``/``user_override`` are DECISIONS
# (a fill or a correction); the engine's own stamps are suggestions it may
# revise. Kept here, next to the data, because the ledger's learning index
# and the suggestion engine both weigh the difference and must weigh it the
# same way.
USER_DECIDED_SOURCES = frozenset({"user", "user_override"})  # arch:deterministic — provenance vocabulary, not strategy

# The CORRECTION subset. Both members of the set above are decisions, but they
# answer different questions: ``user`` filled a slot nobody had an opinion
# about, ``user_override`` changed an answer the engine had already given.
# Only the second is evidence that the engine was WRONG, which is why the
# project learner will act on one of these and needs two of the other.
USER_CORRECTION_SOURCES = frozenset({"user_override"})  # arch:deterministic — provenance vocabulary, not strategy

# Separators and OCR truncation markers at the end of a line description.
_TRAILING_NOISE = re.compile(r"[\s.,:;\-_·…'\"]+$")  # arch:deterministic — text normalization, not content strategy


def normalize_item_description(value: str | None) -> str:
    """Fold a receipt line description to a stable matching key.

    Used to recognise "the same thing I bought last time" — the basis of
    category learning. Receipt OCR truncates ("Apple 'Ingrid Marie..'"),
    varies case, and pads whitespace, so a raw string compare almost never
    matches across two receipts from the same shop.

    Deliberately conservative: case, whitespace and trailing
    ellipsis/punctuation only. It does NOT stem, transliterate, or strip
    accents — two different products must never fold together, because the
    result silently mis-files money. Unicode-aware by construction (no
    ASCII ranges, no locale assumptions — Rule 11): "Äpple" and "äpple"
    fold, "Äpple" and "Apple" do not.
    """
    if not value:
        return ""
    # Unicode-aware casefold (handles ß, İ, Σ/ς — .lower() does not).
    folded = " ".join(value.casefold().split())
    # Trailing OCR truncation markers and separators carry no meaning.
    # A regex, not rstrip(<charset>): rstrip's argument is a SET of
    # characters, which reads like a suffix to most people (ruff B005
    # flags it for exactly that reason) — and here the intent really is
    # "drop any run of these", so say it unambiguously.
    return _TRAILING_NOISE.sub("", folded)


@dataclass(frozen=True, slots=True)
class TaxLine:
    """One VAT/sales-tax bracket on a receipt.

    Sweden: receipts often show 25% / 12% / 6% breakdowns simultaneously
    (standard / food / books-and-transport). EU B2B reverse-charge
    invoices have an empty list and ``reverse_charge=True`` on the
    transaction.

    All amounts are positive decimal strings. Sum of ``amount`` across
    every TaxLine should equal ``Transaction.tax`` within
    ``currency_precision``; the auditor surfaces ``vat_breakdown_mismatch``
    when they don't match.
    """

    rate: str            # percent as string: "25", "12", "6", "0"
    amount: str          # VAT charged at this rate (decimal string)
    taxable_base: str    # net amount the VAT is calculated on (decimal string)


@dataclass(frozen=True, slots=True)
class LineItem:
    """One line on a receipt — a product, a service, a fee.

    ``amount`` is the EXTENDED amount AFTER ``discount`` is applied (i.e.
    the actual line total the customer paid for this item). The receipt's
    total should equal ``sum(items.amount) - discount_total + tax + tip``
    within ``currency_precision`` tolerance — the auditor reconciles.

    ``unit_price`` may be empty when the receipt only shows the extended
    amount (common for restaurants). Don't fabricate it.

    Slugs (``category_slug``, ``project_slug``) are populated by the
    ``transaction-categorize`` and ``project-attribution`` skills. Empty
    string means "unassigned" — the auditor flags transactions where every
    line is unassigned as a categorization gap.

    Phase 1.5 fields:
      - ``item_code`` — SKU / PLU / barcode as printed (free-form). Useful
        for return tracking, statement reconciliation, and "same SKU →
        same category" auto-rules in future phases.
      - ``discount`` — line-level discount amount (decimal string,
        positive). Captured for analytics; the line's ``amount`` already
        reflects the post-discount value, so this is informational.
    """

    item_id: str
    description: str
    quantity: str = ""           # decimal string, e.g. "2", "0.5"; empty = qty 1 implied
    unit_price: str = ""         # decimal string in transaction currency; empty = unknown
    amount: str = "0.00"         # extended amount AFTER any line discount (decimal string)
    category_slug: str = ""
    project_slug: str = ""
    tax_deductible: bool = False
    notes: str = ""
    # ── Phase 1.5 ──
    item_code: str = ""          # SKU / PLU / barcode as printed (free-form)
    discount: str = ""           # line-level discount amount (positive decimal); empty if none
    tax_rate: str = ""           # VAT % as printed on this line ("25", "12", "6", "0"); empty if not printed
    # ── Phase 2 — suggestion provenance ──
    # WHO last set each slug. Surface for the approval flow's per-suggestion
    # trust feedback AND the UI's "suggested by …" badge. Empty == unassigned.
    # Values: "merchant_default" | "merchant_history" | "llm" | "user" | "user_override"
    category_source: str = ""
    project_source: str = ""
    # ── Phase 2.1 — hand-made annotations on the printed row (2026-07-15) ──
    # A receipt is paper, and people draw on it. A pen line through a row is
    # the strongest human signal on the document, and it says something the
    # print does not — most often "I returned this".
    #
    # The split is load-bearing: the vision pass RECORDS the mark, it never
    # interprets it (a struck row can mean returned, voided, or just ticked
    # off — the model cannot know, so guessing would fabricate; Rule 16).
    # Interpretation is the user's, via the option set in the
    # ``item-annotation-resolve`` skill YAML (Rule 12).
    #
    # An annotated row is transcribed at its PRINTED values and is NEVER
    # dropped. Dropping it rewrites what the paper says AND leaves the
    # arithmetic reconciling — so nothing downstream would ever flag it. That
    # exact silence is the bug this field exists to end: the 2026-07-03
    # BAUHAUS receipt was ingested twice and both passes discarded the strike.
    annotation: str = ""             # "" = clean print. Kind vocabulary lives in the skill YAML.
    annotation_note: str = ""        # verbatim handwriting on/near the row; empty if none
    # "" = UNRESOLVED, and an unresolved annotation BLOCKS approval (Rule 21 —
    # a gap the agent observed is never silently accepted). Otherwise an
    # option id from the skill YAML, recording what the USER said the mark means.
    annotation_resolution: str = ""


@dataclass(frozen=True, slots=True)
class Transaction:
    """Verified ledger entry — the canonical record after user approval.

    Every transaction MUST have at least one line item. Receipts with no
    breakdown (just a total) get a single line item with the merchant name
    as ``description`` — never an empty ``items`` list.

    ``content_hash`` of the source file (or canonical receipt JSON when
    digital) provides idempotent dedup: the same receipt scanned twice
    produces the same ``txn_id`` because ingest short-circuits on a hit.

    ``correlation_id`` is the receipt-processing workflow's chain ID. Joins
    to ``decision_log`` so the user can answer "why did the auditor flag
    this transaction?" by clicking through to the decisions UI.

    Accounting fields (Phase 1.5+):
      - ``receipt_number`` — vendor's receipt/invoice number for
        statement reconciliation
      - ``document_type`` — receipt | invoice | credit_note | refund |
        other; affects tax/accounting treatment
      - ``subtotal`` — pre-tax amount (when printed); useful for
        per-item VAT recovery
      - ``vendor_tax_id`` — vendor's VAT/Org number (Sweden: org-nummer);
        also persisted on the Merchant record across receipts
      - ``vendor_address`` — billing address as printed; useful for
        cross-border tax determination
      - ``due_date`` — for invoices, when payment is owed; empty for
        same-day receipts
    """

    txn_id: str
    txn_date: str                # ISO YYYY-MM-DD
    merchant_slug: str
    currency: str                # ISO 4217, uppercase
    total: str                   # decimal string
    tax: str = "0.00"            # decimal string
    project_slug: str = ""       # may be empty for unassigned receipts
    status: TransactionStatus = TransactionStatus.VERIFIED
    items: tuple[LineItem, ...] = field(default_factory=tuple)
    payment_method: str = ""     # free-form: "card-ending-1234", "cash", "transfer"
    source_file: str = ""        # logical path under finance/library/
    content_hash: str = ""       # sha256 of source bytes; empty for manual entries
    correlation_id: str = ""
    notes: str = ""
    created_at: str = ""         # ISO 8601 with TZ
    verified_at: str = ""        # ISO 8601 with TZ; set on user approval
    # ── Accounting fields (Phase 1.5) ──
    receipt_number: str = ""     # vendor receipt/invoice number
    document_type: str = ""      # receipt | invoice | credit_note | refund | other
    subtotal: str = ""           # pre-tax amount (decimal string); empty if not printed
    vendor_tax_id: str = ""      # VAT/Org/EIN; also kept on Merchant record
    vendor_address: str = ""     # billing address as printed
    due_date: str = ""           # ISO YYYY-MM-DD; empty for same-day receipts
    # ── Phase 1.5 — discounts + tip ──
    # Reconciliation: sum(items.amount) - discount_total + tax + tip + rounding ≈ total
    discount_total: str = ""         # transaction-level discount (positive decimal)
    discount_description: str = ""   # free-form: "SUMMER25", "Loyalty 10%"
    tip: str = ""                    # gratuity / service charge (decimal); empty if none
    # ── Phase 1.6 — cash/öre rounding (Swedish öresavrundning etc.) ──
    # Signed adjustment applied to reach the printed total. Since 2010 Swedish
    # CASH totals round to the nearest whole krona (the "Avrundning" line);
    # net + rounding = printed total. VAT-neutral (applied after tax). Card
    # payments have no rounding. Empty when the receipt has none.
    rounding: str = ""
    # ── Phase 1.5 — VAT breakdown ──
    # tax_breakdown sums to ``tax``; auditor flags ``vat_breakdown_mismatch``
    # when sum-of-amounts diverges. Empty tuple is the right default for
    # consumer receipts that print only a total VAT amount, OR for
    # reverse-charge invoices (which also set ``reverse_charge=True``).
    tax_breakdown: tuple[TaxLine, ...] = field(default_factory=tuple)
    buyer_tax_id: str = ""           # buyer's VAT/Org if printed on the invoice
    reverse_charge: bool = False     # EU B2B 0% reverse-charge marker
    # ── Phase 2 — transaction-level project_source (mirrors LineItem) ──
    # Tracks WHO last set the transaction-level ``project_slug``. Same
    # vocabulary as LineItem.project_source; used by the approval flow's
    # trust feedback and the UI's "suggested by …" badge. Empty == unassigned.
    project_source: str = ""
    # ── Merchant provenance (2026-08-05) — see MERCHANT_SOURCES ──
    # WHERE ``merchant_slug`` came from. Empty means unknown, which is what
    # every row written before this axis existed honestly is.
    merchant_source: str = ""
    # ── Capital vs operating (2026-08-05) — see SPEND_KINDS ──
    # Empty = not asserted, which is what every pre-axis row honestly is.
    spend_kind: str = ""
    # ── Phase 2 — audit flags persisted on the ledger row ──
    # Short audit-trail codes computed at ingest time
    # ("totals_mismatch", "duplicate_suspected:<id>", "merchant_auto_created",
    # "future_date", "vat_breakdown_mismatch", etc.). Surfaced to the UI for
    # at-a-glance review during the approval gate. Mirrors the
    # ``TransactionDraft.audit_flags`` field — preserved through the draft
    # → ledger → verified lifecycle so the audit trail survives.
    audit_flags: tuple[str, ...] = field(default_factory=tuple)
    # ── Phase 2.2 (2026-07-28) — settlement / payment state ──
    # A DIFFERENT axis from ``status``: that one says whether the RECORD is
    # trustworthy, these say whether the MONEY moved. A verified invoice can be
    # unpaid; a draft receipt is usually already paid at the till. Everything
    # here defaults to "not asserted" so a vault full of pre-2.2 rows makes no
    # claim about what the user did or didn't pay (Rule 16).
    payment_status: PaymentStatus = PaymentStatus.UNKNOWN
    # WHO set payment_status — same vocabulary as project_source
    # ("user" | "inferred" | ""). An inferred value is a suggestion the user
    # can correct; a user value is never overwritten by inference.
    payment_status_source: str = ""
    paid_date: str = ""          # ISO YYYY-MM-DD; when it was actually settled
    paid_amount: str = ""        # decimal string; only meaningful for partial
    # Bank reconciliation — "I have matched this against my statement".
    # Independent of payment_status: a payment can be made and not yet
    # reconciled, which is exactly the state a monthly check looks for.
    reconciled: bool = False
    reconciled_date: str = ""    # ISO YYYY-MM-DD
    # Expense claims. reimbursable = someone else owes me this;
    # reimbursed = they have actually paid it back.
    reimbursable: bool = False
    reimbursed: bool = False
    # Free-form user tags ("warranty", "disputed", "personal"). The SUGGESTED
    # vocabulary lives in skill YAML, not here — a hardcoded tag list would be
    # exactly the strategy-in-code Rule 12 forbids, and one user's "deductible"
    # is another's irrelevance.
    tags: tuple[str, ...] = field(default_factory=tuple)
    # ── Money-flow direction (2026-08-04) ──
    # A THIRD axis, orthogonal to ``status`` (is the record trustworthy) and
    # ``payment_status`` (did the money move): what KIND of money movement
    # this row is. Closed structural vocabulary (see TXN_TYPES) because
    # aggregation semantics hang off it — ``expense`` is consumption spend,
    # ``income`` is money in, ``transfer`` is your own money changing
    # pockets, ``loan_payment`` is debt service (an outflow, but not
    # consumption). Every pre-existing row is an ``expense`` (the ledger was
    # purchase-only until this field existed), so the default keeps every
    # historical aggregate byte-identical.
    txn_type: str = TXN_TYPE_EXPENSE
    # The model whose response became this row. Empty when that call was
    # not recorded — never filled with whatever model is configured now.
    extraction_model: str = ""

    def total_decimal_str(self) -> str:
        """Return the canonical total amount string (no formatting)."""
        return self.total or "0.00"

    def is_overdue(self, *, today: str) -> bool:
        """Past its due date and still owed. Computed — see ``is_overdue``."""
        return is_overdue(self.payment_status, self.due_date, today=today)

    def outstanding_amount(self) -> str:
        """What is still owed, as a decimal string. "0.00" when nothing is.

        Partial payments are the only case where the answer is neither the
        whole total nor zero, and getting it from ``total - paid_amount``
        in one place stops three call sites inventing three answers.
        """
        from decimal import Decimal, InvalidOperation

        status = self.payment_status
        if status in (PaymentStatus.PAID, PaymentStatus.REFUNDED):
            return "0.00"
        if status == PaymentStatus.UNPAID:
            return self.total or "0.00"
        if status == PaymentStatus.PARTIALLY_PAID:
            try:
                rest = Decimal(self.total or "0") - Decimal(self.paid_amount or "0")
            except (InvalidOperation, ValueError):
                return self.total or "0.00"
            return f"{max(rest, Decimal('0')):.2f}"
        # UNKNOWN — we never established that anything is owed. Saying "the
        # full total is outstanding" would invent a debt.
        return "0.00"


@dataclass(frozen=True, slots=True)
class TransactionDraft:
    """A pending transaction awaiting user approval.

    Same shape as ``Transaction`` minus the verification fields. Lives in
    ``agntspace-finance/pending/`` as markdown until the user clicks
    approve or reject. Reject moves it to ``rejected/`` with the user's
    reason; approve commits it to the ledger and emits the SPO triples.

    Carries the same Phase 1.5 accounting fields as ``Transaction`` so
    nothing extracted from the receipt is dropped at the draft → verified
    boundary.
    """

    draft_id: str
    txn_date: str
    merchant_slug: str
    merchant_raw: str            # what the receipt actually said; preserved for audit
    currency: str
    total: str
    tax: str = "0.00"
    project_slug: str = ""
    items: tuple[LineItem, ...] = field(default_factory=tuple)
    payment_method: str = ""
    source_file: str = ""
    content_hash: str = ""
    correlation_id: str = ""
    notes: str = ""
    audit_flags: tuple[str, ...] = field(default_factory=tuple)
    # ^ short codes like ("totals_mismatch", "duplicate_suspected"). Surfaced
    #   to the user during approval so they know what to check.
    extracted_at: str = ""
    # ── Accounting fields (Phase 1.5) — match Transaction shape ──
    receipt_number: str = ""
    document_type: str = ""
    subtotal: str = ""
    vendor_tax_id: str = ""
    vendor_address: str = ""
    due_date: str = ""
    discount_total: str = ""
    discount_description: str = ""
    tip: str = ""
    rounding: str = ""  # Phase 1.6 — signed öre/cash-rounding adjustment
    # ── Phase 1.5 — VAT (match Transaction shape) ──
    tax_breakdown: tuple[TaxLine, ...] = field(default_factory=tuple)
    buyer_tax_id: str = ""
    reverse_charge: bool = False
    # ── Phase 2 — suggestion provenance (match Transaction shape) ──
    project_source: str = ""
    merchant_source: str = ""
    spend_kind: str = ""
    # ── Phase 2.2 — settlement state (match Transaction shape) ──
    # Carried on the draft so a manually-entered payment, or a paid-at-the-till
    # receipt, survives the draft → ledger boundary instead of being re-asked
    # for after approval.
    payment_status: PaymentStatus = PaymentStatus.UNKNOWN
    payment_status_source: str = ""
    paid_date: str = ""
    paid_amount: str = ""
    reconciled: bool = False
    reconciled_date: str = ""
    reimbursable: bool = False
    reimbursed: bool = False
    tags: tuple[str, ...] = field(default_factory=tuple)
    # ── Money-flow direction (match Transaction shape) ──
    txn_type: str = TXN_TYPE_EXPENSE
    # The model whose response became this draft. See Transaction.
    extraction_model: str = ""


@dataclass(frozen=True, slots=True)
class Merchant:
    """Canonical merchant record. Deduplicated identity across receipts.

    ``aliases`` carries every observed raw form (POS strings, marketplace
    suffixes, foreign-language variants). Updated incrementally by
    ``MerchantResolver.observe_alias()`` — new aliases are surfaced for
    user approval per the session-107 entity-dedup memory (suggest, never
    auto-merge above the comma-prefix threshold).

    ``default_category`` is a hint for the categorize skill — when set, new
    receipts from this merchant get pre-filled. Empty means "no opinion".

    ``tax_id`` is the vendor's VAT/Org/EIN identifier (Sweden: org-nummer;
    EU: VAT number). Auto-populated from receipt extraction when seen the
    first time; subsequent receipts with the same tax_id confirm merchant
    identity (cross-receipt validation).
    """

    merchant_slug: str
    canonical_name: str
    aliases: tuple[str, ...] = field(default_factory=tuple)
    country: str = ""            # ISO 3166-1 alpha-2 ("US", "SE", "DE"); empty if unknown
    default_category: str = ""   # category slug
    default_project: str = ""    # project slug — Phase 3: per-merchant project rule
    notes: str = ""
    last_seen: str = ""          # ISO date of most recent transaction
    tax_id: str = ""             # VAT/Org/EIN; persistent across receipts
    # User-authored free-text hints for the receipt EXTRACTION step (NOT
    # categorization). When set, a receipt resolved to this merchant that
    # shows extraction trouble (empty currency, totals mismatch) triggers a
    # single re-extraction pass with these hints prepended to the prompt.
    # Example: "Total is the row labelled 'ATT BETALA'. Currency is always
    # SEK. Dates print as DD.MM.YYYY." Empty == no hints, no re-extraction.
    extraction_hints: str = ""


@dataclass(frozen=True, slots=True)
class Budget:
    """A spend cap for a (period, scope, category) tuple.

    ``period`` is one of ``"monthly"``, ``"quarterly"``, ``"yearly"``, or
    a literal ``"YYYY-MM"`` / ``"YYYY-Qn"`` / ``"YYYY"`` for one-off budgets.
    Recurring budgets reset each period; one-off budgets do not.

    ``scope_type`` distinguishes global / project / category-only budgets:
        ``"global"``    — applies across everything; ``scope_slug`` empty
        ``"project"``   — applies to one project; ``scope_slug`` is project slug
        ``"category"``  — applies to one category; ``scope_slug`` is category slug

    A budget can have BOTH a project scope and a category filter — that's
    the ``"project"`` scope_type with ``category_slug`` set (e.g. "AI infra
    spending on the Phoenix project capped at $200/month").

    ``amount`` is the cap; ``currency`` is the currency the cap is denominated
    in. Cross-currency consumption is converted at FX rate from the period's
    midpoint (cheap, deterministic, good enough for personal use). The exact
    FX policy lives in ``budget-track/config/`` for Phase 2.
    """

    budget_id: str
    period: str
    scope_type: str              # "global" | "project" | "category"
    scope_slug: str = ""
    category_slug: str = ""
    amount: str = "0.00"
    currency: str = ""
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
