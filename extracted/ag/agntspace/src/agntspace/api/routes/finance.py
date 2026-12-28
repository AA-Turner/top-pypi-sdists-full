"""Finance API — Phase 1.

Surfaces the FinanceLedger, MerchantResolver, and ReceiptIngest services
over HTTP. Routes are designed to mirror the agent-tool surface so the
UI and the agent see the same state.

Mutating routes (commit, update, delete, ingest) go through the
ContractMiddleware in production — the contract action map is in
[api/contract_middleware.py](../contract_middleware.py). Read-only routes
are exempt.

Activity middleware classifications live in
[api/activity_middleware.py](../activity_middleware.py).
"""

from __future__ import annotations

import asyncio
import logging
import mimetypes
import shutil
import time as _time_finance
from pathlib import Path
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel

from agntspace.api.app_cache import app_cache_key

if TYPE_CHECKING:
    from decimal import Decimal

from agntspace.finance import categories as category_config
from agntspace.finance import category_describe, category_service
from agntspace.finance.dates import describe_txn_date_problem, txn_date_problem
from agntspace.finance.ledger import _normalize_amount
from agntspace.finance.photo_links import PHOTO_EXTS, resolve_photo_link
from agntspace.finance.storage import (
    archive_rejected_draft,
    archive_transaction_markdown,
    draft_from_transaction,
    read_draft,
    remove_archived_markdown,
    remove_pending_draft,
    remove_transaction_markdown,
    write_draft,
    write_transaction,
)
from agntspace.finance.types import (
    MERCHANT_SOURCE_USER,
    USER_DECIDED_SOURCES,
    Budget,
    LineItem,
    PaymentStatus,
    TaxLine,
    Transaction,
    TransactionStatus,
)
from agntspace.infra.path_security import confine_or_403
from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/finance", tags=["finance"])


# ────────────────────────────────────────────────────────────────────
# Service handles
# ────────────────────────────────────────────────────────────────────
# "Every row" for a ledger read whose caller needs the full filtered set (a
# detail page's totals). A literal 10000 here silently capped those totals.
_NO_LIMIT = 10**9  # arch:bounded-by-domain — sentinel meaning no limit


def _ledger(request: Request):
    svc = getattr(request.app.state, "finance_ledger", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Finance ledger not wired.")
    return svc


def _merchants(request: Request):
    svc = getattr(request.app.state, "merchant_resolver", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Merchant resolver not wired.")
    return svc


def _ingest(request: Request):
    svc = getattr(request.app.state, "receipt_ingest", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Receipt ingest not wired.")
    return svc


def _writer(request: Request):
    svc = getattr(request.app.state, "vault_writer", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Vault writer not wired.")
    return svc


def _reader(request: Request):
    svc = getattr(request.app.state, "vault_reader", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Vault reader not wired.")
    return svc


def _validate_user_date(value: str, *, field: str, allow_empty: bool) -> str:
    """Accept a user-entered date only if it is a real, PLAUSIBLE calendar day.

    Deliberately stricter than ``ReceiptIngest._normalise_date``, which
    coerces model output and only checks the SHAPE — it would happily pass
    ``2026-02-31`` through, and these values become the folder a record is
    filed under and the period every report groups by.

    ``date.fromisoformat`` alone is NOT enough, and that gap was live: it
    accepts any year in ``1..9999``, so a receipt edited through the UI's
    ``<input type="date">`` year spinner was stored as ``0002-07-04``, refiled
    under ``finance/transactions/0002-07/``, and sorted below every real row
    while its own ``source_file`` still read ``library/2025-07/``. The year
    window in ``finance.dates`` is the missing half of the check.

    Returns the cleaned value. Raises 422 with the offending field named AND
    the reason spelled out, so the UI can say which input to fix and why
    rather than "invalid request".
    """
    text = (value or "").strip()
    if not text:
        if allow_empty:
            return ""
        raise HTTPException(
            status_code=422,
            detail=f"{field} cannot be empty — a transaction needs a date to sit in a period.",
        )
    problem = txn_date_problem(text)
    if problem:
        raise HTTPException(
            status_code=422,
            detail=f"{field}: {describe_txn_date_problem(problem, text)}",
        )
    return text


# ────────────────────────────────────────────────────────────────────
# Request/response models
# ────────────────────────────────────────────────────────────────────
class IngestRequest(BaseModel):
    path: str = ""  # logical or physical path; required if file upload not used


class FxAmount(BaseModel):
    amount: str
    currency: str


class FxTotalRequest(BaseModel):
    """Amounts to normalize into one explicitly selected reporting currency."""

    amounts: list[FxAmount]
    target_currency: str
    as_of: str = ""


class UpdateLineItem(BaseModel):
    item_id: str
    category_slug: str | None = None
    project_slug: str | None = None
    tax_deductible: bool | None = None
    notes: str | None = None
    # Phase 2 — set by the UI when the user-edit path overrides an
    # agent-suggested value. UI passes "user_override" when changing a
    # non-empty agent suggestion, "user" when filling an empty slot. The
    # approve flow uses these to compute Bayesian trust feedback.
    category_source: str | None = None
    project_source: str | None = None
    # WHAT was bought, as printed (2026-08-10). Correctable on a VERIFIED row
    # for the same reason ``txn_date`` is: extraction misreads text off a
    # document, and the only previous remedy was Reopen → Edit fields →
    # re-approve, which releases and re-applies budget consumption for a
    # one-field correction. A live Mareco invoice stored `CMP885441ANOD` where
    # the paper reads `CMP3855411ANOD`, and there was no way to say so.
    # None = leave unchanged. "" IS allowed: an invoice may genuinely print no
    # description (a blank Benämning column is faithful, not a failure).
    description: str | None = None
    item_code: str | None = None


class UpdateTransactionRequest(BaseModel):
    project_slug: str | None = None
    notes: str | None = None
    items: list[UpdateLineItem] = []
    # Phase 2 — accompanying source for transaction-level project edits.
    project_source: str | None = None
    # Money-flow direction (2026-08-04): expense | income | transfer |
    # loan_payment. None = leave unchanged.
    txn_type: str | None = None
    # WHEN it happened (2026-08-05). Correctable on a VERIFIED row, not only
    # on a draft: extraction reads the wrong date off a receipt, and the only
    # previous remedy was Reopen → Edit fields → re-approve, which releases
    # and re-applies budget consumption for what is a one-field correction.
    # ISO YYYY-MM-DD. None = leave unchanged; "" is rejected (a transaction
    # with no date has no period, and every report is keyed on it).
    txn_date: str | None = None


class PaymentUpdateRequest(BaseModel):
    """Settlement state. Every field optional — ``None`` = leave unchanged.

    A DIFFERENT axis from the draft→verified lifecycle: that says whether the
    RECORD is trustworthy, this says whether the MONEY moved.
    """

    payment_status: str | None = None   # "" | unpaid | paid | partially_paid | refunded
    paid_date: str | None = None        # ISO YYYY-MM-DD
    paid_amount: str | None = None      # decimal string; meaningful for partial
    # When payment is OWED (2026-08-05). Previously settable only at manual
    # creation, so an invoice ingested from a receipt could never be given the
    # term it was issued under — and `overdue`, computed from this field, could
    # never become true for it. "" clears.
    due_date: str | None = None         # ISO YYYY-MM-DD
    reconciled: bool | None = None
    reconciled_date: str | None = None
    reimbursable: bool | None = None
    reimbursed: bool | None = None
    tags: list[str] | None = None


class ManualLineItem(BaseModel):
    """One optional line on a hand-entered transaction."""

    description: str = ""
    quantity: str = ""
    unit_price: str = ""
    amount: str = "0.00"
    category_slug: str = ""
    project_slug: str = ""
    notes: str = ""


class CreateTransactionRequest(BaseModel):
    """A transaction the user typed in, with NO source document.

    The gap this closes: every transaction had to come from a receipt via
    /ingest, so cash handed to a person — the case with no paper at all —
    could not be recorded. ``source_file`` and ``content_hash`` are left empty,
    which the model already anticipated ("empty for manual entries").
    """

    merchant: str                       # free text; resolved/created like a typed correction
    txn_date: str                       # ISO YYYY-MM-DD
    total: str
    currency: str = ""
    tax: str = ""
    payment_method: str = ""            # "cash", "transfer", "swish", card-last-4…
    project_slug: str = ""
    category_slug: str = ""             # applied to the synthesized single line
    notes: str = ""
    document_type: str = ""             # blank for a paperless entry
    due_date: str = ""
    items: list[ManualLineItem] = []
    # Settlement state at entry time — a cash payment is normally already paid,
    # but the CALLER says so; nothing here infers it.
    payment_status: str = ""
    paid_date: str = ""
    paid_amount: str = ""
    reimbursable: bool = False
    tags: list[str] = []


class RejectRequest(BaseModel):
    reason: str = ""


class DraftItemEdit(BaseModel):
    """One line item in a draft correction.

    ``item_id`` empty/missing = a NEW line the user added (the engine
    assigns one). The UI always sends the FULL edited list, so this
    supports add / remove / edit in a single PATCH.
    """
    description: str = ""
    quantity: str = ""
    unit_price: str = ""
    amount: str = "0.00"
    item_code: str = ""
    tax_rate: str = ""
    category_slug: str | None = None
    project_slug: str | None = None
    item_id: str | None = None


class DraftTaxLineEdit(BaseModel):
    """One VAT/sales-tax bracket in a draft correction.

    ``rate`` is a percent label ("25", "12"); ``amount`` + ``taxable_base``
    go through the same decimal normaliser as totals. The UI sends the FULL
    edited breakdown — an empty list CLEARS a stale/hallucinated breakdown so
    ``vat_breakdown_mismatch`` can clear.
    """
    rate: str = ""
    amount: str = ""
    taxable_base: str = ""


class AnnotationResolveRequest(BaseModel):
    """Body for ``POST /transactions/{id}/annotations/{item_id}/resolve``.

    ``option_id`` is a key from the ``item-annotation-resolve`` skill YAML —
    the ids are deliberately NOT an enum here, because the option set is the
    skill's to define and re-defining it in Python would put strategy back in
    code (Rule 12). Unknown ids are rejected by the engine, not the schema.
    """

    option_id: str


class DraftCorrectionRequest(BaseModel):
    """Body for ``PATCH /transactions/{id}/draft`` — hand-correct a draft.

    Every field optional: provided overrides, omitted keeps the existing
    extracted value. ``items``, when present, REPLACES the whole line-item
    list. The catch-all for any extraction failure (wrong merchant / date /
    currency / total / lines) regardless of cause.
    """
    merchant_raw: str | None = None
    txn_date: str | None = None
    currency: str | None = None
    total: str | None = None
    tax: str | None = None
    subtotal: str | None = None
    discount_total: str | None = None
    discount_description: str | None = None
    payment_method: str | None = None
    vendor_tax_id: str | None = None
    vendor_address: str | None = None
    receipt_number: str | None = None
    items: list[DraftItemEdit] | None = None
    tax_breakdown: list[DraftTaxLineEdit] | None = None


class ReextractRequest(BaseModel):
    """Body for ``POST /transactions/{id}/reextract`` — optional model picker.

    ``model`` empty/None = use the configured receipt-vision default (then
    the provider's general routing). Set to an installed vision model name
    to re-read the receipt with a stronger model. Backward compatible: an
    empty POST body re-extracts with the default, exactly as before.
    """
    model: str | None = None
    # Review-before-apply: commit=False computes the proposed re-read WITHOUT
    # persisting (returns {prior, proposed} for a diff). Default True = apply.
    commit: bool = True


class SuggestRequest(BaseModel):
    """Body for ``POST /transactions/{id}/suggest`` — optional model picker.

    ``model`` empty/None = use the ``finance-categorize`` slot, then the
    provider's default text model. Set to a text-capable model to re-run
    categorization with it. Backward compatible: an empty POST body
    re-suggests with the default, exactly as before.
    """
    model: str | None = None
    # Review-before-apply: commit=False computes the proposed suggestions
    # WITHOUT persisting (returns {prior, proposed} for a diff). Default True.
    commit: bool = True


class MerchantUpsert(BaseModel):
    canonical_name: str
    slug: str = ""
    aliases: list[str] = []
    country: str = ""
    default_category: str = ""
    default_project: str = ""
    notes: str = ""


class MerchantSettingsRequest(BaseModel):
    """Body for `PUT /merchants/{slug}/settings` — going-forward edits.

    All fields None=unchanged, ""=clear, value=set. Preserves
    canonical_name / aliases / tax_id (not in this surface). Does NOT
    re-tag historical txns — that's the retroactive apply-defaults path.
    """
    default_category: str | None = None
    default_project: str | None = None
    extraction_hints: str | None = None
    notes: str | None = None


class ApplyDefaultsRequest(BaseModel):
    """Body for `POST /merchants/{slug}/apply-defaults`.

    Both fields optional. Pass either or both. When provided, the merchant
    record is updated AND every existing verified txn for that merchant is
    re-tagged. Empty string clears the default for that merchant going
    forward (but does NOT clear values on historical txns).
    """
    category_slug: str | None = None
    project_slug: str | None = None
    apply_to_history: bool = True   # Set False to only update merchant record


class BudgetUpsertRequest(BaseModel):
    period: str
    scope_type: str = "global"   # "global" | "project" | "category"
    scope_slug: str = ""
    category_slug: str = ""
    amount: str = "0.00"
    currency: str = ""
    notes: str = ""


class GenerateReportRequest(BaseModel):
    period: str = ""             # "YYYY-MM" | "YYYY-Qn" | "YYYY" | "monthly" | "quarterly" | "yearly"
    scope: str = "all"           # "all" | "deductible_only"


# ────────────────────────────────────────────────────────────────────
# Read paths
# ────────────────────────────────────────────────────────────────────
@router.get("/transactions")
async def list_transactions(
    request: Request,
    since: str = "",
    until: str = "",
    merchant_slug: str = "",
    project_slug: str = "",
    category_slug: str = "",
    currency: str = "",
    status: str = "",
    search: str = "",
    payment_status: str = "",
    overdue: bool = False,
    txn_type: str = "",
    include_sub_projects: bool = True,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    """List transactions newest-first. Default filter excludes archived + rejected.

    ``search`` matches a substring (case-insensitive) against the merchant
    slug OR any line item description on the transaction. Powers the
    unified ledger UI's single search box.

    ``project_slug`` naming a parent project also matches its sub-projects
    unless ``include_sub_projects=false``.
    """
    ledger = _ledger(request)
    from agntspace.finance.project_tree import project_filter

    project = await project_filter(
        getattr(request.app.state, "project_service", None),
        project_slug,
        include_sub_projects=include_sub_projects,
    )
    # The user's configured wall clock, so "overdue" answers the question the
    # user is actually asking rather than UTC's or the server OS's version.
    # Derived per request; never a stored flag, which is stale the next day.
    from agntspace.infra.timezone import local_today

    overdue_before = local_today() if overdue else ""
    rows = await ledger.list_transactions(
        since=since,
        until=until,
        merchant_slug=merchant_slug,
        project_slug=project,
        category_slug=category_slug,
        currency=currency,
        status=status,
        search=search,
        payment_status=payment_status,
        overdue_before=overdue_before,
        txn_type=txn_type,
        limit=limit,
        offset=offset,
    )
    # Rule 20: ``count: len(rows)`` is post-slice and lies once the result
    # exceeds ``limit``. Fetch the true total via the dedicated count
    # query that uses the same WHERE clause but no LIMIT/OFFSET.
    total = await ledger.count_transactions(
        since=since,
        until=until,
        merchant_slug=merchant_slug,
        project_slug=project,
        category_slug=category_slug,
        currency=currency,
        status=status,
        search=search,
        payment_status=payment_status,
        overdue_before=overdue_before,
        txn_type=txn_type,
    )
    transactions = [_transaction_to_dict(t) for t in rows]
    await _overlay_extraction_models(request, transactions)
    return {
        # ``count`` retained as deprecated alias for backward compat with
        # any UI consumer that hasn't switched yet. New consumers MUST
        # source from ``total`` per Rule 20.
        "count": len(rows),
        "total": total,
        "has_more": (offset + len(rows)) < total,
        "transactions": transactions,
        "privacy_filtered": getattr(ledger, "privacy_filtered", False) is True,
    }


@router.get("/items")
async def list_items(
    request: Request,
    since: str = "",
    until: str = "",
    merchant_slug: str = "",
    project_slug: str = "",
    category_slug: str = "",
    currency: str = "",
    status: str = "",
    search: str = "",
    include_sub_projects: bool = True,
    limit: int = 500,
    offset: int = 0,
) -> dict:
    """List individual LINE ITEMS (the actual things bought) across all
    receipts, newest-first, with each line's parent-transaction context.

    Distinct from ``/transactions`` which returns one row per receipt. This
    flattens every receipt's line items into one stream so the dashboard
    Items view can show + filter the actual purchases — including
    split-receipt line items that carry their own project.

    ``project_slug`` matches the EFFECTIVE project (the line's own project
    else its receipt's). Pass ``project_slug=__none__`` for items with no
    effective project at all. Rule 20 shape: ``{items, total, has_more}``.
    A parent project also matches its sub-projects unless
    ``include_sub_projects=false``.
    """
    ledger = _ledger(request)
    from agntspace.finance.project_tree import project_filter

    project = await project_filter(
        getattr(request.app.state, "project_service", None),
        project_slug,
        include_sub_projects=include_sub_projects,
    )
    rows = await ledger.list_line_items(
        since=since,
        until=until,
        merchant_slug=merchant_slug,
        project_slug=project,
        category_slug=category_slug,
        currency=currency,
        status=status,
        search=search,
        limit=limit,
        offset=offset,
    )
    total = await ledger.count_line_items(
        since=since,
        until=until,
        merchant_slug=merchant_slug,
        project_slug=project,
        category_slug=category_slug,
        currency=currency,
        status=status,
        search=search,
    )
    return {
        "count": len(rows),  # deprecated alias; new consumers use total
        "total": total,
        "has_more": (offset + len(rows)) < total,
        "items": rows,
    }


@router.get("/transactions/{txn_id}")
async def get_transaction(request: Request, txn_id: str) -> dict:
    txn = await _ledger(request).get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    _skip, _hours = _category_ctx(request)
    out = _transaction_to_dict(
        txn, include_items=True, skip_phrases=_skip, settled_after_hours=_hours,
    )
    await _overlay_extraction_models(request, [out])
    # tax_breakdown + merchant_raw live ONLY in the draft markdown (the ledger
    # row carries neither), so the edit-fields modal can't seed them without
    # reading the durable pending file. Surface them for drafts so the user can
    # SEE and correct a stale/hallucinated VAT breakdown — fail-soft: if the
    # markdown is missing/unreadable the modal falls back to slug + empty.
    if txn.status == TransactionStatus.DRAFT:
        try:
            reader = _reader(request)
            draft = read_draft(reader, txn_id) if reader is not None else None
            if draft is not None:
                out["merchant_raw"] = draft.merchant_raw or ""
                out["tax_breakdown"] = [
                    {"rate": tl.rate, "amount": tl.amount,
                     "taxable_base": tl.taxable_base}
                    for tl in (draft.tax_breakdown or ())
                ]
        except Exception:
            log.debug("get_transaction: draft markdown enrich failed for %s",
                      txn_id, exc_info=True)
        # Stale merchant BINDING (2026-07-28, mareco-fix). `merchant_raw` (what
        # the receipt says) and `merchant_slug` (which merchant record the row
        # is attached to) are two different facts, and they can disagree — a
        # re-extract that corrected a misread name leaves the row bound to the
        # merchant minted from the misread. The card renders the binding and
        # the edit modal renders the raw, so the user sees two different names
        # for one vendor with nothing explaining it, and cannot fix it: the
        # modal only PATCHes CHANGED fields, and the merchant field already
        # shows the correct name. Say it out loud here so the UI can offer the
        # re-link (Rule 26 — a wrong state must explain itself AND offer the
        # action). Computed server-side so the client never re-derives slugs.
        try:
            raw = (out.get("merchant_raw") or "").strip()
            bound_slug = (out.get("merchant_slug") or "").strip()
            merchants = _merchants(request)
            if raw and bound_slug and merchants is not None:
                bound = await merchants.get(bound_slug)
                if bound is not None:
                    out["merchant_canonical_name"] = bound.canonical_name
                    resolved = await merchants.resolve(raw)
                    # Stale iff the receipt's name resolves somewhere ELSE (or
                    # nowhere yet — a merchant this name would create).
                    out["merchant_binding_stale"] = (
                        resolved is None or resolved.merchant_slug != bound_slug
                    )
        except Exception:
            log.debug("get_transaction: merchant binding check failed for %s",
                      txn_id, exc_info=True)
        # Live attribution progress — this GET is what the expanded card
        # refreshes from, so it is where "assignment is still running" must
        # be visible (the list rows carry no items and no verdict).
        await _overlay_suggest_progress(request, [out])
        await _overlay_sibling_context(request, [out])
        await _overlay_split_parent(request, [out])
    return out


# Verdicts a still-running suggestion pass could change. ``split_mixed`` is
# deliberately absent: attributed lines are never re-attributed, so a mixed
# receipt can only stay mixed — its explanation holds whatever the queue says.
_SUGGEST_UPGRADABLE_CODES = frozenset({"pending", "no_evidence", "split_partial", "no_lines"})  # arch:deterministic — the verdict vocabulary of project_attribution_state (which codes a re-run can revise), structural to that classifier, not a content decision

# Work-queue → user vocabulary. The queue's "failed" means "scheduled for
# retry" (see WorkQueue.get_status), which reads as terminal to anyone else.
_SUGGEST_JOB_STATE = {"pending": "queued", "running": "running", "failed": "retrying"}  # arch:deterministic — WorkQueue status enum → display label, a fixed schema mapping


async def _overlay_suggest_progress(request: Request, rows: list[dict]) -> None:
    """Stamp LIVE ``finance_suggest`` job state onto draft rows in place.

    The serializer's ``project_attribution`` verdict answers "has the
    classifier had its chance?" by AGE (the same ``settled`` floor the
    category badge uses) — the honest answer when nothing better is known.
    This overlay knows better: a non-terminal ``finance_suggest`` job for
    the draft means the pass is queued/running/retrying RIGHT NOW, so the
    verdict becomes ``pending`` with the job's measured state attached
    (Rule 20 — attempts are counts, not guesses), and the card can show
    progress instead of a verdict the next minute may overturn.

    Only upgrades verdicts a run could still change, never invents one:
    rows with no explanation owed (header filed, user decided) stay
    untouched. Fail-open — a queue that isn't wired or errors leaves the
    age-based verdict standing, which was the truth before this existed.
    """
    targets = {
        str(row.get("txn_id") or ""): row
        for row in rows
        if isinstance(row.get("project_attribution"), dict)
        and row["project_attribution"].get("code") in _SUGGEST_UPGRADABLE_CODES
    }
    targets.pop("", None)
    if not targets:
        return
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        return
    try:
        jobs, _total = await work_queue.list_jobs_of_type(
            "finance_suggest", limit=200,
        )
    except Exception:
        log.debug("finance_suggest progress overlay failed", exc_info=True)
        return
    live: set[str] = set()
    for job in jobs:
        state = _SUGGEST_JOB_STATE.get(str(job.get("status") or ""))
        if state is None:
            continue
        row = targets.get(str((job.get("payload") or {}).get("draft_id") or ""))
        if row is None:
            continue
        verdict = row["project_attribution"]
        row["project_attribution"] = {
            **verdict,
            "code": "pending",
            "job_state": state,
            "attempts": int(job.get("attempts") or 0),
        }
        live.add(str(row.get("txn_id") or ""))
    # The queue is the truth we now HAVE. An age-based `pending` with no
    # live job is a spinner over nothing (owner 2026-08-16: "running for a
    # crazy long time" — the pass had finished; the draft was merely young).
    # Downgrade it to what it is: no evidence to apply.
    for txn_id, row in targets.items():
        verdict = row["project_attribution"]
        if txn_id in live or verdict.get("code") != "pending" or not verdict.get("age_based"):
            continue
        row["project_attribution"] = {
            **{k: v for k, v in verdict.items() if k != "age_based"},
            "code": "no_evidence",
        }


_SPLIT_LINEAGE_PREFIX = "split_from_multi_receipt:"


def _lineage_parent_hash(row: dict) -> str:
    for flag in row.get("audit_flags") or ():
        if isinstance(flag, str) and flag.startswith(_SPLIT_LINEAGE_PREFIX):
            parts = flag.split(":")
            if len(parts) >= 3:
                return parts[1]
    return ""


async def _overlay_split_parent(request: Request, rows: list[dict]) -> None:
    """Stamp ``split_parent_id`` on every DRAFT split from a photo, so the
    card can offer "Undo split" (hardening #2) — independent of the project
    verdict (a child with a project set, or a split_mixed one, can still be
    un-split). Resolved from the lineage hash prefix; absent when the parent
    is gone. Fail-open."""
    ledger = getattr(request.app.state, "finance_ledger", None)
    if ledger is None:
        return
    cache: dict[str, str] = {}
    for row in rows:
        if row.get("status") != "draft":
            continue
        parent = _lineage_parent_hash(row)
        if not parent:
            continue
        if parent not in cache:
            try:
                cache[parent] = await ledger.find_by_content_hash_prefix(parent)
            except Exception:
                cache[parent] = ""
        if cache[parent]:
            row["split_parent_id"] = cache[parent]


async def _overlay_sibling_context(request: Request, rows: list[dict]) -> None:
    """Offer the project a draft's SAME-PHOTO siblings were filed to.

    A merchant born from a multi-receipt split has no history, so every
    merchant-keyed tier is blind to it — while the strongest possible context
    sits one receipt over: the user already filed the Marina berth from the
    same photo to boatlife-scampi. Owner 2026-08-16: "why is the model not
    smart enough to see relevant merchants for projects, that context must be
    used". This reads that context and OFFERS it (`sibling_project`, with the
    sibling ids as evidence) on the card — never stamps it: it is an inference
    across merchants, and one click by the user is what turns it into a
    decision the learner can then read at this merchant (Rule 27).

    Only for drafts whose header is unassigned and whose siblings agree on
    exactly ONE project. Fail-open on any ledger error.
    """
    ledger = getattr(request.app.state, "finance_ledger", None)
    if ledger is None:
        return
    for row in rows:
        verdict = row.get("project_attribution")
        if not isinstance(verdict, dict) or verdict.get("code") in ("split_mixed", "no_lines"):
            continue
        if row.get("project_slug"):
            continue
        parent = _lineage_parent_hash(row)
        if not parent:
            continue
        try:
            history = await ledger.sibling_project_history(
                parent, exclude_txn_id=str(row.get("txn_id") or ""),
            )
        except Exception:
            log.debug("sibling context overlay failed", exc_info=True)
            continue
        decided = [(tid, proj) for tid, proj in history if proj]
        projects = {proj for _tid, proj in decided}
        if len(projects) > 1:
            continue  # siblings disagree — nothing honest to offer
        if not projects:
            # No sibling has decided yet — fall back to what the USER set on
            # the merged parent before splitting (hardening #1). Carried on
            # each child as `split_parent_project:<slug>` by split_draft; the
            # parent itself is rejected, so it never appears in `history`.
            inherited = ""
            for flag in row.get("audit_flags") or ():
                if isinstance(flag, str) and flag.startswith("split_parent_project:"):
                    inherited = flag.split(":", 1)[1].strip()
                    break
            if not inherited:
                continue
            row["project_attribution"] = {
                **verdict,
                "sibling_project": inherited,
                "sibling_of": [],
                "siblings_total": len(history),
                "from_parent": True,
            }
            continue
        (project,) = projects
        row["project_attribution"] = {
            **verdict,
            "sibling_project": project,
            "sibling_of": [tid for tid, _p in decided],
            "siblings_total": len(history),
        }


@router.get("/pending")
async def list_pending(request: Request, limit: int = 100, offset: int = 0) -> dict:
    """Return drafts awaiting user approval (status='draft').

    Rule 20 shape: ``count`` retained for backward compat but is the
    sliced length; new consumers MUST source from ``total``.
    """
    ledger = _ledger(request)
    rows = await ledger.list_transactions(status="draft", limit=limit, offset=offset)
    total = await ledger.count_transactions(status="draft")
    _dskip, _dhours = _category_ctx(request)
    drafts = [
        _transaction_to_dict(
            t, include_items=True, skip_phrases=_dskip,
            settled_after_hours=_dhours,
        )
        for t in rows
    ]
    await _overlay_extraction_models(request, drafts)
    await _overlay_suggest_progress(request, drafts)
    await _overlay_sibling_context(request, drafts)
    await _overlay_split_parent(request, drafts)
    return {
        "count": len(rows),  # deprecated alias for backward compat
        "total": total,
        "has_more": (offset + len(rows)) < total,
        "drafts": drafts,
    }


class DuplicateDraftSelection(BaseModel, extra="forbid"):
    draft_id: str
    duplicate_of: str
    revision: str


class ReconcileRequest(BaseModel, extra="forbid"):
    after_draft_id: str = ""
    archive_duplicate: DuplicateDraftSelection | None = None


async def _approve_duplicate_draft(request: Request, selection: DuplicateDraftSelection) -> dict:
    """The loopback exemption alone is insufficient for an archive request."""
    from agntspace.finance.reconcile import archive_reconciled_duplicate
    from agntspace.security.middleware import (
        ActionDenied,
        AgentFrozen,
        ConfirmationRequired,
        enforce,
    )

    principal = request.scope.get("state", {}).get("access_principal")
    access = getattr(request.app.state, "access", None)
    if (
        getattr(principal, "via", None) != "loopback"
        or getattr(principal, "scope", None) != "full"
        or access is None
        or any(h in request.headers for h in ("forwarded", "x-forwarded-for", "x-forwarded-host", "x-real-ip"))
    ):
        raise HTTPException(403, "Approve the duplicate on the primary computer.")
    cookie = access.cookie_from(request.headers)
    session = await access.sessions.verify(cookie) if cookie else None
    if not session or session.get("scope") != "full":
        raise HTTPException(403, "Sign in with a full-access session to approve this duplicate.")
    contract = getattr(request.app.state, "contract", None)
    paths = _vault_paths(request)
    if contract is None or paths is None:
        raise HTTPException(503, "The contract or vault is unavailable.")
    if getattr(request.app.state, "frozen", False):
        raise HTTPException(403, "The emergency stop is active.")
    confirmed = request.headers.getlist("x-contract-confirmed") == ["true"]
    try:
        enforce(contract, "delete_transaction", skip_confirmation=confirmed)
    except (ActionDenied, AgentFrozen) as exc:
        raise HTTPException(403, str(exc)) from exc
    except ConfirmationRequired as exc:
        raise HTTPException(428, str(exc)) from exc
    if not confirmed:
        # A more permissive contract still cannot approve a duplicate.
        raise HTTPException(428, "Confirm archiving this particular duplicate draft.")
    try:
        archived = await archive_reconciled_duplicate(
            reader=_reader(request), ledger=_ledger(request), writer=_writer(request),
            paths=paths, **selection.model_dump(),
        )
    except OSError as exc:
        raise HTTPException(500, "Could not archive this duplicate. Check its pending and rejected copies.") from exc
    if not archived:
        raise HTTPException(409, "Check the pending draft and its retained transaction, then reconcile again.")
    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="finance_duplicate_draft_archived",
                summary=f"Archived the duplicate draft {selection.draft_id} after confirmation",
                details=selection.model_dump(),
                importance="medium",
            )
            request.state.activity_recorded = True
        except Exception:
            log.exception("Could not record duplicate draft archival for %s", selection.draft_id)
    return {"archived_duplicates": 1, "archived": selection.model_dump()}


@router.post("/reconcile")
async def reconcile_finance_drafts(request: Request, body: ReconcileRequest | None = None) -> dict:
    """Live recovery for orphan drafts whose markdown exists but whose
    ledger row never landed.

    Walks ``agntspace-finance/pending/*.md`` and re-commits any draft
    whose ``draft_id`` is missing from the ledger. Idempotent — drafts
    already present in the ledger are skipped via the per-draft pre-check
    AND ``commit_transaction``'s own ``content_hash`` dedup.

    The boot-time pass at ``main.py`` already runs this on every startup,
    so this admin endpoint exists for the case where the user hits SQLite
    lock contention mid-session and doesn't want to restart to recover
    the orphans. Closes the 2026-04-29 gap where the ONLY recovery path
    was a process restart.

    No body runs recovery and lists duplicate_candidates, leaving those files
    in pending/. To continue, pass next_after_draft_id as after_draft_id.
    A signed-in local owner can submit one reviewed entry as
    archive_duplicate. That operation revalidates the pair without a sweep.
    """
    if body is not None and body.archive_duplicate is not None:
        if body.after_draft_id:
            raise HTTPException(422, "Approve one duplicate separately from a recovery scan.")
        return await _approve_duplicate_draft(request, body.archive_duplicate)
    reader = _reader(request)
    if reader is None:
        raise HTTPException(status_code=503, detail="vault reader not wired")
    ledger = _ledger(request)
    if ledger is None:
        raise HTTPException(status_code=503, detail="finance ledger not wired")

    # Reuse the same reconciler the boot pass calls — single source of
    # truth so a future change to the recovery contract lands in one
    # place. ``activity_logger`` and ``merchants`` are BOTH optional in
    # the reconciler (it's defensive about missing deps), so we read
    # them straight off ``app.state`` instead of through ``_merchants(...)``
    # which would 503 the route on a vault that hasn't seeded a merchant
    # resolver yet (early boot, fresh install, fixture configurations).
    from agntspace.finance.reconcile import reconcile_pending_drafts

    activity_logger = _activity(request)
    merchants = getattr(request.app.state, "merchant_resolver", None)
    summary = await reconcile_pending_drafts(
        reader=reader,
        ledger=ledger,
        after_draft_id=body.after_draft_id if body else "",
        merchants=merchants,
        activity_logger=activity_logger,
        # A manual sweep, like boot, can only report duplicates.
        writer=_writer(request),
        paths=_vault_paths(request),
    )
    return summary


@router.get("/health")
async def finance_health(request: Request) -> dict:
    h = _ledger(request).health()
    return {
        "ledger": h,
        "merchants_wired": bool(getattr(request.app.state, "merchant_resolver", None)),
        "ingest_wired": bool(getattr(request.app.state, "receipt_ingest", None)),
    }


@router.get("/categories")
async def list_categories(request: Request, include_usage: bool = False) -> dict:
    """Return the live finance category taxonomy.

    Source of truth is the ``transaction-categorize`` skill's
    ``config/categories.yaml`` block (Rule 12: strategy lives in skills).
    Vault overrides at
    ``system/skills/finance/transaction-categorize/config/categories.yaml``
    win automatically — the skill loader merges vault > bundled defaults.

    Caller pattern: dropdown rendering in the finance UI. Cached in the
    frontend at page load; no need to call per row. Re-fetched when the
    user edits the YAML (mtime-based cache invalidation in SkillLoader)
    or mutates the taxonomy through the management routes below.

    Response shape: ``{"categories": [{"slug": str, "description": str,
    "typical_merchants": [str]}], "dont_autoclassify": [str],
    "fallback": bool}``. ``fallback=True`` surfaces when the skill loader
    isn't wired or the YAML is malformed so the UI can still render a
    sensible default list.

    ``include_usage=true`` (the management tab) adds ``usage``
    (``{slug: {line_items, merchants, budgets}}`` — true COUNT(*) totals,
    Rule 20) and ``orphans`` (slugs carrying usage that are no longer in
    the taxonomy — surfaced, never hidden).
    """
    try:
        return await category_service.build_categories_view(
            getattr(request.app.state, "skills", None),
            getattr(request.app.state, "finance_ledger", None),
            include_usage=include_usage,
        )
    except category_service.CategoryViewUnavailable as exc:
        return _category_fallback(exc.reason)


# arch:deterministic — degraded-mode mirror of the shipped categories.yaml
# slug set. ONLY surfaces when the skill loader path fails (which means the
# wheel/vault is broken). Keeping it here so the UI dropdown is never empty
# even on a half-wired install. Keep in sync with
# defaults/skills/finance/transaction-categorize/config/categories.yaml.
_CATEGORY_FALLBACK_SLUGS: tuple[str, ...] = (  # arch:deterministic — emergency fallback when transaction-categorize skill YAML can't load; the YAML is the strategy, this is the safety net
    # The MAIN categories only. Degraded mode exists so a dropdown is never
    # empty; offering 89 leaves when the taxonomy is unreadable would be a
    # worse guess than offering the 16 branches. Kept in sync with the
    # shipped categories.yaml by
    # tests/unit/finance/test_standard_taxonomy_shipped.py — the previous
    # list had silently drifted to a taxonomy that no longer existed.
    "housing", "food-drink", "home-garden", "transport", "boating",
    "health-personal", "clothing", "technology", "leisure", "education",
    "pets", "people-gifts", "work-business", "financial", "income", "other",
)


def _category_fallback(reason: str) -> dict:
    return {
        "categories": [{"slug": s, "description": ""} for s in _CATEGORY_FALLBACK_SLUGS],
        "dont_autoclassify": [],
        "fallback": True,
        "fallback_reason": reason,
    }


# ────────────────────────────────────────────────────────────────────
# Category management — thin HTTP adapters over
# finance/category_service.py, the ONE orchestration path shared with the
# manage_categories agent tool (Rule 25). The service owns the write
# lock, the YAML mutation, the ledger retag, the graph propagation, and
# the activity event; these handlers own request parsing + HTTP status
# mapping only.
# ────────────────────────────────────────────────────────────────────


class CategoryCreateRequest(BaseModel):
    slug: str
    description: str
    typical_merchants: list[str] = []
    parent: str = ""


class CategoryUpdateRequest(BaseModel):
    description: str | None = None
    typical_merchants: list[str] | None = None
    new_slug: str | None = None
    # None = leave the parent alone; "" = promote to a main category.
    parent: str | None = None


class CategorySkipListRequest(BaseModel):
    items: list[str]


def _category_error(exc: category_config.CategoryConfigError) -> HTTPException:
    status = {
        "slug_exists": 409,
        "slug_missing": 404,
        "config_malformed": 500,
        "skills_unavailable": 503,
        "skill_missing": 503,
        "ledger_unavailable": 503,
    }.get(exc.code, 400)
    return HTTPException(status_code=status, detail=str(exc))


def _category_service_refs(request: Request) -> dict:
    """The app.state refs every category mutation hands to the service."""
    state = request.app.state
    return {
        "skills": getattr(state, "skills", None),
        "ledger": getattr(state, "finance_ledger", None),
        "graph": getattr(state, "knowledge_graph", None),
        "graph_ready": bool(getattr(state, "ready", True)),
        "activity": _activity(request),
        "via": "ui",
    }


@router.post("/categories")
async def create_category(request: Request, body: CategoryCreateRequest) -> dict:
    """Add a category to the taxonomy. Live immediately (no restart)."""
    refs = _category_service_refs(request)
    try:
        return await category_service.create_category(
            skills=refs["skills"],
            slug=body.slug,
            description=body.description,
            typical_merchants=body.typical_merchants,
            parent=body.parent,
            activity=refs["activity"],
            via=refs["via"],
        )
    except category_config.CategoryConfigError as exc:
        raise _category_error(exc) from exc


class CategorySuggestRequest(BaseModel):
    slug: str
    hint: str = ""
    typical_merchants: list[str] = []
    model: str | None = None


# Not in ROUTE_CONTRACT_MAP, deliberately and for the same reason the rest of
# this block isn't: category management is a user-initiated UI action, not an
# agent action (the contract governs the agent). This one spends money, which
# is the one thing that sets it apart — but it is spent by the user pressing a
# button on their own taxonomy, exactly like the re-suggest control on a draft.
@router.post("/categories/suggest-description")
async def suggest_category_description(
    request: Request, body: CategorySuggestRequest,
) -> dict:
    """Draft a description for a category the user is about to create.

    Nothing is saved: the draft is returned for the user to edit, and
    reaches the taxonomy only through POST/PUT below when they press
    Add/Save.

    The draft is grounded in this vault's live taxonomy, which is what
    makes it usable rather than generic — it comes back in the language
    the user's other descriptions are written in, in their house style,
    cross-referencing only buckets that exist. See
    ``finance/category_describe.py``.

    Failures are honest and specific (Rule 26): each carries a stable
    ``code`` and a sentence naming what to do about it, because "Suggest
    failed" on a modal the user cannot save without is a dead end.
    """
    state = request.app.state
    try:
        view = await category_service.build_categories_view(
            getattr(state, "skills", None),
            getattr(state, "finance_ledger", None),
        )
        categories = view.get("categories") or []
    except category_service.CategoryViewUnavailable:
        # Degraded read: the fallback list carries slugs but no descriptions,
        # so it would ground the language/style half of the prompt with
        # nothing. Draft from the slug list alone rather than refusing.
        categories = _category_fallback("suggest").get("categories") or []

    settings = getattr(state, "settings", None)
    try:
        result = await category_describe.suggest_description(
            llm=getattr(state, "finance_model", getattr(state, "llm", None)),
            skills=getattr(state, "skills", None),
            slug=body.slug,
            categories=categories,
            hint=body.hint,
            typical_merchants=body.typical_merchants,
            language=getattr(settings, "locale", "") or "",
            model=body.model,
            model_router=getattr(state, "model_router", None),
        )
    except category_describe.CategoryDescribeError as exc:
        status = {
            "no_slug": 400,
            "llm_unavailable": 503,
            "timeout": 504,
        }.get(exc.code, 502)
        raise HTTPException(
            status_code=status, detail=str(exc), headers={"X-Failure-Code": exc.code},
        ) from exc

    # Rule 13: the user asked the agent for help naming a bucket. Low
    # importance — it is a keystroke-level assist, and the decision it
    # feeds (create/update) logs its own event.
    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="category_description_suggested",
                summary=f"Drafted a description for finance category '{result['slug']}'",
                details={
                    "slug": result["slug"],
                    "model": result["model"],
                    "grounded_in": result["grounded_in"],
                    "via": "ui",
                },
                importance="low",
            )
        except Exception:
            log.debug("activity log failed for category_description_suggested", exc_info=True)

    return result


class CategoryMergeRequest(BaseModel):
    sources: list[str]
    target: str


@router.post("/categories/merge")
async def merge_categories(request: Request, body: CategoryMergeRequest) -> dict:
    """Fold one or more categories into another.

    The de-duplication path for a taxonomy that grew synonyms (``tools`` /
    ``tools-general``). Retags every ledger reference, unions the sources'
    typical merchants into the survivor, restores the one-budget-per-scope
    invariant, and follows into the knowledge graph — see
    ``category_service.merge_categories``.

    Response carries true retag counts (Rule 20) plus what happened to the
    merchants and budgets, because a merge silently changing a spending cap
    is exactly the kind of thing the user must be told about.
    """
    refs = _category_service_refs(request)
    try:
        return await category_service.merge_categories(
            skills=refs["skills"],
            ledger=refs["ledger"],
            graph=refs["graph"],
            graph_ready=refs["graph_ready"],
            sources=body.sources,
            target=body.target,
            activity=refs["activity"],
            via=refs["via"],
        )
    except category_config.CategoryConfigError as exc:
        raise _category_error(exc) from exc


@router.put("/categories/skip-list")
async def update_category_skip_list(
    request: Request, body: CategorySkipListRequest,
) -> dict:
    """Replace the don't-autoclassify list (items the LLM must leave
    uncategorized for user review — gift cards, refunds, deposits)."""
    refs = _category_service_refs(request)
    try:
        return await category_service.set_skip_list(
            skills=refs["skills"],
            items=body.items,
            activity=refs["activity"],
            via=refs["via"],
        )
    except category_config.CategoryConfigError as exc:
        raise _category_error(exc) from exc


@router.put("/categories/{slug}")
async def update_category(
    request: Request, slug: str, body: CategoryUpdateRequest,
) -> dict:
    """Edit a category's description/merchants, and/or rename its slug.

    A rename retags every ledger reference (line items, merchant defaults,
    budgets) BEFORE the YAML moves, then follows into the knowledge graph
    — see category_service.update_category. Response reports true retag
    counts (Rule 20).
    """
    refs = _category_service_refs(request)
    try:
        return await category_service.update_category(
            skills=refs["skills"],
            ledger=refs["ledger"],
            graph=refs["graph"],
            graph_ready=refs["graph_ready"],
            slug=slug,
            description=body.description,
            typical_merchants=body.typical_merchants,
            new_slug=body.new_slug,
            parent=body.parent,
            activity=refs["activity"],
            via=refs["via"],
        )
    except category_config.CategoryConfigError as exc:
        raise _category_error(exc) from exc


@router.delete("/categories/{slug}")
async def delete_category(
    request: Request, slug: str, reassign_to: str = category_config.OTHER_SLUG,
) -> dict:
    """Delete a category, reassigning its ledger usage to ``reassign_to``
    (default ``other``). Retagged rows are stamped ``category_source="user"``
    — the user decided where the bucket's contents go."""
    refs = _category_service_refs(request)
    try:
        return await category_service.delete_category(
            skills=refs["skills"],
            ledger=refs["ledger"],
            graph=refs["graph"],
            graph_ready=refs["graph_ready"],
            slug=slug,
            reassign_to=reassign_to,
            activity=refs["activity"],
            via=refs["via"],
        )
    except category_config.CategoryConfigError as exc:
        raise _category_error(exc) from exc


# ────────────────────────────────────────────────────────────────────
# Photo serving — used by chat UI to render images sent via channels
# (Telegram photo intercept writes ![Photo](/api/finance/photo/<file>)
# into the conversation; the chat's react-markdown loads through this
# endpoint) AND by the finance UI to render the attached receipt next to
# every transaction. Only serves files inside the finance vault subtree;
# anything else is 403.
# ────────────────────────────────────────────────────────────────────
_PHOTO_EXTS = PHOTO_EXTS


def _serve_finance_file(paths, candidate: Path, *, source_dir: Path) -> FileResponse:
    """Serve a verified candidate path under ``source_dir`` with proper headers.

    Caller is responsible for the ``relative_to`` traversal check; we just
    pick the media type and build the response.
    """
    media_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
    return FileResponse(
        path=str(candidate),
        media_type=media_type,
        headers={"Cache-Control": "private, no-store"},
    )


@router.get("/photo/{filename}")
async def serve_finance_photo(request: Request, filename: str) -> Response:
    """Serve a receipt photo by the name a channel linked it under.

    A Telegram photo is linked in chat as the name it arrived with; filing
    renames it to ``library/YYYY-MM/<draft_id><ext>``, so a bare-name lookup
    alone cannot find a filed photo. ``finance.photo_links`` follows the
    records filing wrote (the file itself, the intake-name record, then the
    draft markdown that still names the intake file). ``inbox/quarantine``
    stays searchable by name so a PARKED receipt can be looked at from the
    "needs attention" card (2026-08-16).

    Refuses any name containing separators or ``..``, and any extension
    outside the photo set, so the endpoint cannot be used to read arbitrary
    vault files; every resolved path is confined to ``finance/inbox`` or
    ``finance/library``; a photo that has since LEFT finance (rerouted or
    re-filed to a project, knowledge base or the buy list) is a 307 to its
    ``/api/attachment/preview/`` URL, which confines to its own roots.
    A miss is a 404 whose detail names WHY (Rule 26):
    ``photo_not_recorded`` (no record names this file) or
    ``photo_file_missing`` (a record does, but its file is gone).
    """
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=403, detail="Access denied")
    ext = Path(filename).suffix.lower()
    if ext not in _PHOTO_EXTS:
        raise HTTPException(status_code=415, detail=f"Unsupported extension: {ext}")
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired")

    ledger = getattr(request.app.state, "finance_ledger", None)
    from agntspace.api.private_access import require_visible_file

    require_visible_file(request, f"finance/inbox/{filename}")
    found = await resolve_photo_link(paths, ledger, filename)
    if found.path is not None:
        require_visible_file(request, found.path)
    if found.redirect:
        return RedirectResponse(found.redirect, status_code=307)
    if found.path is None:
        raise HTTPException(
            status_code=404,
            detail={"code": found.reason, "filename": filename},
        )
    return _serve_finance_file(paths, found.path, source_dir=found.path.parent)


@router.get("/transactions/{txn_id}/attachment")
async def serve_transaction_attachment(request: Request, txn_id: str) -> FileResponse:
    """Serve the original receipt or invoice attached to a transaction.

    This is the canonical UI surface for "show me the document this
    transaction was extracted from". It looks up the transaction's
    ``source_file`` field via the ledger and serves whatever it points at,
    constrained to ``finance/inbox/`` and ``finance/library/`` to prevent
    arbitrary-file disclosure if the field has been tampered with.

    Returns 404 when the transaction has no attachment (e.g. a manually
    entered transaction, or a draft whose original was deleted before it
    was attached).
    """
    ledger = _ledger(request)
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired")

    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    source = (txn.source_file or "").replace("\\", "/").strip()
    if not source:
        raise HTTPException(status_code=404, detail="No attachment recorded")
    # Constrain to finance/ subtree
    if not (
        source.startswith("finance/inbox/")
        or source.startswith("finance/library/")
    ):
        raise HTTPException(status_code=403, detail="Attachment outside finance vault")
    ext = Path(source).suffix.lower()
    if ext not in _PHOTO_EXTS:
        raise HTTPException(status_code=415, detail=f"Unsupported extension: {ext}")
    physical = paths.resolve(source)
    finance_root = paths.resolve("finance")
    confine_or_403(physical, finance_root, detail="Path traversal refused")
    if not physical.exists() or not physical.is_file():
        raise HTTPException(status_code=404, detail="Attachment file missing")
    return _serve_finance_file(paths, physical, source_dir=finance_root)


# ────────────────────────────────────────────────────────────────────
# Merchants
# ────────────────────────────────────────────────────────────────────
@router.get("/merchants")
async def list_merchants(request: Request, limit: int = 100, offset: int = 0) -> dict:
    resolver = _merchants(request)
    rows = await resolver.list_merchants(limit=limit, offset=offset)
    total = await resolver.count_merchants()
    return {
        # ``count`` is the post-slice length (deprecated alias). Rule 20: read
        # ``total`` for the true merchant count — ``count`` lies once limit hits.
        "count": len(rows),
        "total": total,
        "has_more": offset + len(rows) < total,
        "merchants": [
            {
                "merchant_slug": m.merchant_slug,
                "canonical_name": m.canonical_name,
                "aliases": list(m.aliases),
                "country": m.country,
                "default_category": m.default_category,
                "default_project": m.default_project,
                "last_seen": m.last_seen,
                "notes": m.notes,
                "tax_id": m.tax_id,
            }
            for m in rows
        ],
    }


@router.get("/merchants/{merchant_slug}")
async def get_merchant(request: Request, merchant_slug: str) -> dict:
    m = await _merchants(request).get(merchant_slug)
    if m is None:
        raise HTTPException(status_code=404, detail=f"Merchant not found: {merchant_slug}")
    return {
        "merchant_slug": m.merchant_slug,
        "canonical_name": m.canonical_name,
        "aliases": list(m.aliases),
        "country": m.country,
        "default_category": m.default_category,
        # These three were missing while the LIST endpoint above returned them,
        # so fetching one merchant told you less than fetching all of them —
        # and `tax_id` in particular is now editable, so a reader that can't
        # see it can't show what it is about to change.
        "default_project": m.default_project,
        "extraction_hints": m.extraction_hints,
        "tax_id": m.tax_id,
        "last_seen": m.last_seen,
        "notes": m.notes,
    }


class MerchantMergeRequest(BaseModel):
    """Body for ``POST /merchants/merge`` — fold ``source`` into ``target``."""

    source: str
    target: str
    # Default True preserves the behaviour every existing caller relies on:
    # a merge exists to teach the resolver that the duplicate spelling means
    # the survivor. False is the hallucinated-name case — see merge_merchants.
    keep_alias: bool = True


@router.post("/merchants/merge")
async def merge_merchants(request: Request, body: MerchantMergeRequest) -> dict:
    """Fold one merchant into another — the de-duplication path.

    A duplicate merchant is not cosmetic: it splits one shop's history across
    two slugs, so every spend report under-counts both halves and the ledger
    shows the same shop twice. Duplicates arrive from a vision model misreading a
    name (the real 2026-08-05 case: "Stora Coop Värmdö" read as "Stora Coop
    Värnamo"), from POS spelling variants, and from marketplace suffixes.

    Order matters and mirrors ``category_service.merge_categories``: retag the
    LEDGER first, then the registry. A failure between the two leaves a
    retryable state (rows already point at the survivor) rather than a
    registry that has forgotten a merchant whose transactions still name it.

    The source's canonical name becomes an ALIAS of the survivor, which is the
    whole reason to merge rather than delete: the next receipt that produces
    the duplicate spelling must resolve to the survivor instead of re-creating
    it. Send ``keep_alias: false`` when the source name was HALLUCINATED rather
    than misspelled — then the rows still move but the name is forgotten, so a
    genuine receipt from the real shop of that name doesn't file itself here
    years later.

    Moving one misattributed row is a DIFFERENT operation — see
    ``PUT /transactions/{txn_id}/merchant``. Merge moves every row by design.

    Returns true counts (Rule 20) — measured from ``rowcount``, never
    estimated, because the user is being told how many of their transactions
    just moved.
    """
    source = (body.source or "").strip()
    target = (body.target or "").strip()
    if not source or not target:
        raise HTTPException(status_code=400, detail="source and target are required")
    if source == target:
        raise HTTPException(
            status_code=400, detail="source and target must be different merchants",
        )
    merchants = _merchants(request)
    if await merchants.get(source) is None:
        raise HTTPException(status_code=404, detail=f"unknown merchant: {source}")
    if await merchants.get(target) is None:
        raise HTTPException(status_code=404, detail=f"unknown merchant: {target}")

    retagged = await _ledger(request).retag_merchant(source, target)
    merged = await merchants.merge_merchants(
        source, target, keep_alias=body.keep_alias,
    )
    # `top_merchants` is a summary field (summary.py), so folding one merchant
    # into another changes the cached dashboard figures for every period.
    invalidate_finance_summary_cache(request)
    return {
        "ok": True,
        "source": source,
        "target": target,
        "retagged": retagged,
        "aliases_moved": merged["aliases_moved"],
        "canonical_kept": merged["canonical_kept"],
        "kept_alias": body.keep_alias,
    }


@router.delete("/merchants/{merchant_slug}")
async def delete_merchant(request: Request, merchant_slug: str) -> dict:
    """Delete a merchant that nothing references.

    REFUSES with 409 when transactions or budgets still point at it, naming
    the counts and pointing at merge. Deleting a referenced merchant would
    orphan every one of those rows — the slug is the only link between a
    transaction and its counterparty, and an orphaned row cannot be found by
    merchant, reported on, or repaired without hand-editing the ledger.
    Merge is the operation that has somewhere to put the rows; delete is only
    for the genuinely unused record (an orphan left behind by a misread, which
    is exactly how they arise).
    """
    merchants = _merchants(request)
    if await merchants.get(merchant_slug) is None:
        raise HTTPException(status_code=404, detail=f"unknown merchant: {merchant_slug}")
    refs = await _ledger(request).count_merchant_references(merchant_slug)
    if refs["transactions"] or refs["budgets"]:
        raise HTTPException(
            status_code=409,
            detail={
                "error": "merchant_in_use",
                "message": (
                    f"{merchant_slug} still has {refs['transactions']} "
                    f"transaction(s) and {refs['budgets']} budget(s). Merge it "
                    "into another merchant instead — that moves the rows; "
                    "deleting would orphan them."
                ),
                "references": refs,
            },
        )
    await merchants.delete_merchant(merchant_slug)
    return {"ok": True, "merchant_slug": merchant_slug, "references": refs}


@router.put("/merchants/{merchant_slug}")
async def upsert_merchant(
    request: Request, merchant_slug: str, body: MerchantUpsert,
) -> dict:
    """Update an existing merchant or create a new one. Idempotent."""
    slug = await _merchants(request).upsert_merchant(
        slug=body.slug or merchant_slug,
        canonical_name=body.canonical_name,
        aliases=body.aliases,
        country=body.country,
        default_category=body.default_category,
        notes=body.notes,
    )
    if not slug:
        raise HTTPException(status_code=400, detail="canonical_name is required")
    return {"ok": True, "merchant_slug": slug}


class MerchantIdentityRequest(BaseModel):
    """Body for ``PUT /merchants/{slug}/identity``. None=unchanged."""

    canonical_name: str | None = None
    # "" clears a fabricated id. `upsert_merchant` cannot express this — there
    # "" means "the receipt didn't print one", which must never blank a
    # previously observed value.
    tax_id: str | None = None
    # REPLACES the alias list ([] removes all). The only way to take a name
    # back off a merchant: `add_alias` has no counterpart and `upsert_merchant`
    # unions rather than sets, so a name written by a merge was permanent.
    aliases: list[str] | None = None


@router.put("/merchants/{merchant_slug}/identity")
async def update_merchant_identity(
    request: Request, merchant_slug: str, body: MerchantIdentityRequest,
) -> dict:
    """Correct WHO a merchant record says it is — its display name and tax id.

    Distinct from ``/settings`` (which is going-forward-only: defaults and
    extraction hints that shape FUTURE receipts) because a name is retroactive
    by nature — it re-labels every historical row the moment it changes. The
    two are separate endpoints, and separate editors in the UI, so the user is
    never told "applies to future receipts only" about a change that is
    visible on a receipt from 2019.

    Also the ONLY route that can remove an alias — a merge writes the losing
    name onto the survivor, and nothing could take it back off, so a
    hallucinated name folded in by mistake was permanent.

    Does NOT change the slug; see ``MerchantResolver.update_identity``.
    """
    merchants_svc = _merchants(request)
    try:
        updated = await merchants_svc.update_identity(
            merchant_slug,
            canonical_name=body.canonical_name,
            tax_id=body.tax_id,
            aliases=body.aliases,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(
            status_code=404, detail=f"Merchant not found: {merchant_slug}",
        )
    record = await merchants_svc.get(merchant_slug)
    return {
        "ok": True,
        "merchant_slug": merchant_slug,
        "canonical_name": record.canonical_name if record else "",
        "tax_id": record.tax_id if record else "",
        "aliases": list(record.aliases) if record else [],
    }


@router.put("/merchants/{merchant_slug}/settings")
async def update_merchant_settings(
    request: Request, merchant_slug: str, body: MerchantSettingsRequest,
) -> dict:
    """Going-forward-only edit of a merchant's defaults + extraction hints.

    The merchant convergence page's editor. Each field is None=unchanged,
    ""=clear, value=set — preserves canonical_name / aliases / tax_id which
    aren't touched here. Does NOT re-tag historical transactions; that's the
    retroactive ``/apply-defaults`` endpoint reachable from the ledger row.

    ``extraction_hints`` only affects FUTURE ingests (the conditional
    re-extraction pass), so there's nothing retroactive to apply for it.
    """
    merchants_svc = _merchants(request)
    existing = await merchants_svc.get(merchant_slug)
    if existing is None:
        raise HTTPException(
            status_code=404, detail=f"Merchant not found: {merchant_slug}"
        )
    slug = await merchants_svc.upsert_merchant(
        slug=merchant_slug,
        canonical_name=existing.canonical_name,
        aliases=list(existing.aliases),
        country=existing.country,
        default_category=body.default_category,
        default_project=body.default_project,
        extraction_hints=body.extraction_hints,
        notes=existing.notes if body.notes is None else body.notes,
        tax_id=existing.tax_id,
    )
    if not slug:
        raise HTTPException(status_code=500, detail="merchant update failed")
    updated = await merchants_svc.get(slug)
    return {
        "ok": True,
        "merchant_slug": slug,
        "default_category": updated.default_category if updated else "",
        "default_project": updated.default_project if updated else "",
        "extraction_hints": updated.extraction_hints if updated else "",
    }


# ────────────────────────────────────────────────────────────────────
# Merchant suggestions — resolve placeholder ("unspecified") merchants
# from the user's own purchase history (data-driven, never fabricated).
# ────────────────────────────────────────────────────────────────────
class ApplyMerchantSuggestionsRequest(BaseModel):
    merchant_slug: str = ""  # apply all suggestions FOR this suggested merchant
    txn_ids: list[str] = []  # or only these transactions
    min_confidence: float = 0.5  # or all suggestions at/above this confidence


@router.get("/merchant-suggestions")
async def merchant_suggestions(request: Request, min_confidence: float = 0.5) -> dict:
    """Suggest real merchants for placeholder-merchant transactions, grounded in
    the user's own history (same item / same category), grouped by suggested
    merchant for bulk approval. No writes. Rule 20: ``total`` is the group count.
    """
    from agntspace.finance.merchant_suggest import (
        PLACEHOLDER_MERCHANTS,
        compute_suggestions,
        group_suggestions,
    )

    ledger = _ledger(request)
    # Degrade, never 503: an unwired resolver only disables the
    # name-in-description signal, and the two history signals still work.
    sugs = await compute_suggestions(
        ledger,
        min_confidence=min_confidence,
        merchant_resolver=getattr(request.app.state, "merchant_resolver", None),
        skills=getattr(request.app.state, "skills", None),
    )
    groups = group_suggestions(sugs)
    unspecified = 0
    for slug in PLACEHOLDER_MERCHANTS:
        if slug:
            unspecified += await ledger.count_transactions(merchant_slug=slug)
    # The ledger banner counts rows a merchant is ASKED for (590 here); this
    # endpoint's population is every blank (720), because the suggester can
    # legitimately place an income row's counterparty too. Both numbers are
    # true and they are one click apart, so the modal is given BOTH rather
    # than left to present the larger one as the to-do count — a page whose
    # two surfaces disagree is trusted at neither.
    from agntspace.finance.merchant_cleanup import compute_cleanup_view

    view = await compute_cleanup_view(
        ledger,
        merchant_resolver=getattr(request.app.state, "merchant_resolver", None),
        skills=getattr(request.app.state, "skills", None),
    )
    return {
        "groups": groups,
        "total": len(groups),
        "has_more": False,
        "suggested_txns": len(sugs),
        "unspecified_txns": unspecified,
        "needs_merchant_txns": view["totals"]["needs_merchant"],
    }


@router.post("/merchant-suggestions/apply")
async def apply_merchant_suggestions(
    request: Request, body: ApplyMerchantSuggestionsRequest,
) -> dict:
    """Apply merchant suggestions. Recomputes server-side so the applied merchant
    is the grounded one (never arbitrary client input), then applies the subset
    matching ``merchant_slug`` (a group), ``txn_ids``, or the confidence floor.
    """
    from agntspace.finance.merchant_suggest import apply_suggestions, compute_suggestions

    ledger = _ledger(request)
    sugs = await compute_suggestions(
        ledger,
        min_confidence=body.min_confidence,
        merchant_resolver=getattr(request.app.state, "merchant_resolver", None),
        skills=getattr(request.app.state, "skills", None),
    )
    want_ids = set(body.txn_ids)
    mapping: dict[str, str] = {}
    for s in sugs:
        if want_ids and s["txn_id"] not in want_ids:
            continue
        if body.merchant_slug and s["merchant_slug"] != body.merchant_slug:
            continue
        mapping[s["txn_id"]] = s["merchant_slug"]
    applied = await apply_suggestions(ledger, mapping)

    act = _activity(request)
    if act is not None:
        try:
            act.log(
                category="user",
                action="merchant_suggestions_applied",
                summary=f"Applied {applied} merchant suggestion(s)",
                details={"applied": applied, "merchant_slug": body.merchant_slug or "(all)"},
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            pass
    return {"ok": True, "applied": applied, "requested": len(mapping)}


@router.get("/merchant-cleanup")
async def merchant_cleanup(
    request: Request, limit: int = 100, offset: int = 0,
) -> dict:
    """Transactions with no merchant, grouped by description and classified.

    The entry point for finishing an import's merchant gaps. Grouped because
    the DECISION is per description — 54 rows saying "Apple.com iCloud
    prenumeration" are one judgement, not 54 — and classified because the
    three piles need three different answers (see `merchant_cleanup`).

    Rule 20: every count in ``totals`` is measured over the WHOLE population
    before ``limit`` slices the groups for display, and ``total`` is the
    group count, not the length of the page.
    """
    from agntspace.finance.merchant_cleanup import compute_cleanup_view

    view = await compute_cleanup_view(
        _ledger(request),
        merchant_resolver=getattr(request.app.state, "merchant_resolver", None),
        skills=getattr(request.app.state, "skills", None),
    )
    groups = view["groups"]
    page = groups[offset : offset + limit] if limit > 0 else groups
    return {
        "items": page,
        "total": len(groups),
        "has_more": offset + len(page) < len(groups),
        "totals": view["totals"],
    }


class AssignMerchantBatchRequest(BaseModel):
    """Body for ``POST /transactions/assign-merchant`` — one decision, N rows."""

    txn_ids: list[str] = []
    merchant_slug: str = ""


@router.post("/transactions/assign-merchant")
async def assign_merchant_batch(
    request: Request, body: AssignMerchantBatchRequest,
) -> dict:
    """Point a whole group of transactions at one merchant.

    The bulk counterpart to ``PUT /transactions/{txn_id}/merchant``. It exists
    because the unit of DECISION is the description, not the row: 54
    transactions reading "Apple.com iCloud prenumeration" are one judgement,
    and making the browser issue 54 sequential requests to express it is not a
    workflow. Distinct from ``POST /merchants/merge``, which moves EVERY row
    of one merchant and is the wrong tool when only a subset is affected.

    Refuses an unknown merchant and an empty slug for the same reason the
    single-row route does — arriving at "unresolved" by hand makes rows
    unfindable by merchant with no way back. To record that a row HAS no
    merchant, use ``POST /transactions/no-merchant``, which says so explicitly.
    """
    txn_ids = [t.strip() for t in body.txn_ids if t and t.strip()]
    target = (body.merchant_slug or "").strip()
    if not txn_ids:
        raise HTTPException(status_code=422, detail="txn_ids is required")
    if not target:
        raise HTTPException(
            status_code=422,
            detail="merchant_slug is required — pick the merchant these "
                   "transactions actually belong to",
        )
    if await _merchants(request).get(target) is None:
        raise HTTPException(status_code=404, detail=f"unknown merchant: {target}")

    ledger = _ledger(request)
    assigned, skipped = 0, 0
    for txn_id in txn_ids:
        if await ledger.get_transaction(txn_id) is None:
            skipped += 1
            continue
        if await ledger.update_transaction_meta(
            txn_id, merchant_slug=target, merchant_source=MERCHANT_SOURCE_USER,
        ):
            assigned += 1
        else:
            skipped += 1
    # `top_merchants` is a summary field, so rows moving between merchants
    # changes the cached dashboard figures for every period.
    invalidate_finance_summary_cache(request)
    return {
        "ok": True, "merchant_slug": target, "assigned": assigned,
        "skipped": skipped, "requested": len(txn_ids),
    }


class NoMerchantRequest(BaseModel):
    """Body for ``POST /transactions/no-merchant`` — settle the blank."""

    txn_ids: list[str] = []
    # False REOPENS the question, so a decision made in bulk is reversible.
    settled: bool = True


@router.post("/transactions/no-merchant")
async def mark_transactions_without_merchant(
    request: Request, body: NoMerchantRequest,
) -> dict:
    """Record that these transactions have NO merchant to recover.

    Not a merchant assignment and not a clear: the row keeps its placeholder
    slug because the merchant genuinely is unspecified. What changes is that
    the blank becomes an ANSWER (``merchant_source='none_recorded'``) instead
    of an open task, so cleanup surfaces stop counting it.

    This exists because the alternative is worse. 518 of this vault's blank
    rows describe only what was bought, and the import's own source marks
    them unspecified too — there is nothing to look up. Without a way to say
    "there is no merchant here", the only way to clear the banner is to
    invent one, which is the fabrication Rule 16 forbids and the junk-merchant
    failure the assign dialog was rewritten to prevent.
    """
    from agntspace.finance.types import (
        MERCHANT_SOURCE_NONE_RECORDED,
        normalize_merchant_source,
    )

    txn_ids = [t.strip() for t in body.txn_ids if t and t.strip()]
    if not txn_ids:
        raise HTTPException(
            status_code=422, detail="txn_ids is required — nothing to settle",
        )
    ledger = _ledger(request)
    target = MERCHANT_SOURCE_NONE_RECORDED if body.settled else ""
    updated, skipped = 0, 0
    for txn_id in txn_ids:
        txn = await ledger.get_transaction(txn_id)
        if txn is None:
            skipped += 1
            continue
        # Refuse to overwrite a REAL provenance. This route only ever moves a
        # row between "blank, unanswered" and "blank, answered" — a row that
        # already carries an imported or user-set merchant is not its business,
        # and silently restamping one would erase where that merchant came from.
        current = normalize_merchant_source(txn.merchant_source)
        if body.settled and current not in ("", MERCHANT_SOURCE_NONE_RECORDED):
            skipped += 1
            continue
        if not body.settled and current != MERCHANT_SOURCE_NONE_RECORDED:
            skipped += 1
            continue
        if await ledger.update_transaction_meta(txn_id, merchant_source=target):
            updated += 1
        else:
            skipped += 1
    return {
        "ok": True, "settled": body.settled, "updated": updated,
        "skipped": skipped, "requested": len(txn_ids),
    }


# ────────────────────────────────────────────────────────────────────
# Ingest (manual trigger)
# ────────────────────────────────────────────────────────────────────
@router.post("/ingest")
async def ingest_existing_file(request: Request, body: IngestRequest) -> dict:
    """Ingest a receipt file already in the vault.

    The path may be logical (``finance/inbox/r1.jpg``) or absolute. The
    file remains in place — this endpoint does not move it. The watcher
    (when enabled in Phase 1.5) will move processed files to ``library/``
    automatically.
    """
    if not body.path:
        raise HTTPException(status_code=400, detail="path is required")
    physical: Path
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is not None:
        physical = paths.resolve(body.path)
    else:
        physical = Path(body.path)
    result = await _ingest(request).ingest(physical, source_logical_path=body.path)
    return result.to_dict()


@router.post("/ingest/upload")
async def ingest_upload(request: Request, file: UploadFile = File(...)) -> dict:
    """Upload a receipt and ingest it in one call.

    The file is saved to ``finance/inbox/`` then handed to the ingest
    engine. Useful for the UI's drag-and-drop UX without going through
    the watcher.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="filename is required")
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired")
    inbox = paths.resolve("finance/inbox")
    inbox.mkdir(parents=True, exist_ok=True)
    target = inbox / Path(file.filename).name
    try:
        with target.open("wb") as fp:
            shutil.copyfileobj(file.file, fp)
    finally:
        await file.close()
    logical = f"finance/inbox/{target.name}"
    result = await _ingest(request).ingest(target, source_logical_path=logical)
    return result.to_dict()


# ────────────────────────────────────────────────────────────────────
# Approval gate
# ────────────────────────────────────────────────────────────────────
@router.post("/transactions/{txn_id}/approve")
async def approve_draft(request: Request, txn_id: str) -> dict:
    """Promote a draft to verified. Mirrors the memory-approval pattern.

    Side effects: ledger row flipped to ``verified``, canonical markdown
    written to ``transactions/YYYY-MM/``, Bayesian trust feedback emitted
    on the ``Financial reports`` domain for each surviving agent suggestion
    (``"good"`` when the user accepted it, ``"needs_improvement"`` when
    they overrode it). Phase 2 will additionally decrement matching budgets
    and emit SPO triples.
    """
    ledger = _ledger(request)
    writer = _writer(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if txn.status not in (TransactionStatus.DRAFT, TransactionStatus.REJECTED):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot approve transaction in status '{txn.status.value}'",
        )
    # A hand-made mark the user hasn't ruled on BLOCKS approval (Rule 21 — an
    # observed gap is never silently accepted). This is the whole point of the
    # substrate: the 2026-07-03 BAUHAUS draft reconciled to the cent WITH its
    # struck row included, so nothing else here would have stopped it going
    # into the ledger as ordinary spend. 409 (not 400) — the draft is fine, it
    # just isn't ready, and the body names each row so the UI can deep-link.
    await _block_approval_on_unresolved_annotations(request, txn_id)
    # Snapshot the BEFORE-approval state so we can compute trust feedback
    # against the agent's last suggestions. The user may have edited line
    # items after the suggestion engine ran — those overrides ARE the
    # signal we want. ``user`` source means the user filled an empty
    # slot (no agent suggestion to grade); ``user_override`` means they
    # changed an agent value (the agent missed it).
    feedback_summary = await run_sync_service(_emit_trust_feedback_for_approval, request, txn)

    ok = await ledger.update_transaction_status(txn_id, TransactionStatus.VERIFIED)
    if not ok:
        raise HTTPException(status_code=500, detail="ledger update failed")
    # Re-fetch to get verified_at populated, then materialise markdown
    txn = await ledger.get_transaction(txn_id)
    if txn is not None:
        try:
            write_transaction(writer, txn)
        except Exception:
            log.exception("approve: markdown write failed for %s", txn_id)
    # The pending/ file is the draft's WORKING copy — settled means gone
    # (2026-08-14; the canonical record is now the row + transactions/
    # mirror). Nothing ever removed these before: 172 verified leftovers
    # had accumulated in the live vault. Never blocks the approval.
    paths = _vault_paths(request)
    if paths is not None:
        remove_pending_draft(paths, txn_id)
    # Phase 2 — auto-consume budgets matching this transaction. Idempotent
    # on (budget_id, txn_id), so re-approving (e.g. after reopen) does not
    # double-count. Failures here never block the approval — the txn is
    # ledger-canonical regardless of whether budget consumption succeeded.
    budget_summary: dict = {"consumed": [], "skipped": []}
    try:
        budget_summary = await ledger.consume_budget(txn_id)
    except Exception:
        log.exception("approve: consume_budget failed for %s", txn_id)
    # This approval may have just changed what the learners would say about
    # this merchant — re-ask on its still-pending drafts (Rule 27).
    sweep_summary: dict = {"queued": 0, "mode": "", "reason": "sweep_failed"}
    try:
        sweep_summary = await _resuggest_stale_siblings(request, txn)
    except Exception:
        log.exception("approve: stale-sibling sweep failed for %s", txn_id)
    # Verified spend lands in the period totals + top categories/merchants.
    # Invalidate so the next dashboard poll reflects the new state.
    invalidate_finance_summary_cache(request)
    return {
        "ok": True,
        "txn_id": txn_id,
        "status": "verified",
        "trust_feedback": feedback_summary,
        "budget_consumption": budget_summary,
        "resuggest_sweep": sweep_summary,
    }


async def _resuggest_stale_siblings(request: Request, txn) -> dict:
    """Queue a re-suggest for this merchant's OTHER still-pending drafts.

    A correction only becomes training data at the moment its receipt is
    VERIFIED — both project learners read verified rows only — so this is
    exactly when every pending draft from the same merchant goes stale: each
    was suggested against the pre-correction history and keeps showing the
    old project until something re-runs the engine on it. Until 2026-08-12
    nothing did. Measured live: 13 pending ``anthropic-pbc`` drafts still
    carried the old project days after the user had corrected and approved
    20 receipts — every one they opened re-showed the answer they had
    already overridden, which reads as "the system is not learning"
    (Rule 27b — a correction must be able to win, and it cannot win on a
    surface nobody re-asks).

    Fires only when the approved receipt actually carries a USER-decided
    project (header or any line): an approval that adds no user project
    evidence cannot change what the learner answers, so sweeping on it
    would be churn. Re-runs go through the existing ``finance_suggest``
    work-queue job (deduplicated — approving twenty corrected receipts in
    a row collapses to one pending job per draft) for retry + LLM-health
    deferral; with no queue wired (minimal setups) it degrades to an inline
    engine pass. ``suggest_all`` is idempotent and only ever revises
    engine-stamped values, so a draft the user already touched is never
    disturbed. Never raises — the approval is canonical regardless.

    Brand-folded sibling merchants (``seasea-nacka`` vs ``seasea``) are NOT
    swept: the fold is the learner's vocabulary, not the ledger's, and
    those drafts still converge when their own suggest pass next runs.
    """
    summary: dict = {"queued": 0, "mode": "", "reason": ""}
    if txn is None or not txn.merchant_slug:
        summary["reason"] = "no_merchant"
        return summary
    decided = (txn.project_source or "") in USER_DECIDED_SOURCES or any(
        (item.project_source or "") in USER_DECIDED_SOURCES
        for item in (txn.items or ())
    )
    if not decided:
        summary["reason"] = "no_user_project_evidence"
        return summary
    work_queue = getattr(request.app.state, "work_queue", None)
    engine = getattr(request.app.state, "suggestion_engine", None)
    if work_queue is None and engine is None:
        summary["reason"] = "no_queue_or_engine"
        return summary
    ledger = _ledger(request)
    # 200 is a scan bound, not a count the user sees (Rule 20): a merchant
    # with more pending drafts than that is a different problem, and the
    # overflow still converges on open / manual re-suggest. Logged when hit
    # so the cap is never silent.
    scan_cap = 200
    try:
        drafts = await ledger.list_transactions(
            merchant_slug=txn.merchant_slug,
            status=TransactionStatus.DRAFT.value,
            limit=scan_cap,
        )
    except Exception:
        log.exception(
            "resuggest sweep: could not list pending drafts for %s",
            txn.merchant_slug,
        )
        summary["reason"] = "list_failed"
        return summary
    if len(drafts) == scan_cap:
        log.warning(
            "resuggest sweep: %s has %d+ pending drafts — swept the newest "
            "%d, the rest converge on open/re-suggest",
            txn.merchant_slug, scan_cap, scan_cap,
        )
    for draft in drafts:
        if draft.txn_id == txn.txn_id:
            continue
        try:
            if work_queue is not None:
                await work_queue.enqueue(
                    "finance_suggest", {"draft_id": draft.txn_id},
                    deduplicate=True,
                )
                summary["mode"] = "queue"
            else:
                await engine.suggest_all(draft.txn_id, commit=True)
                summary["mode"] = "inline"
            summary["queued"] += 1
        except Exception:
            log.exception(
                "resuggest sweep: could not schedule %s", draft.txn_id,
            )
    return summary


async def _block_approval_on_unresolved_annotations(request: Request, txn_id: str) -> None:
    """Refuse approval while a marked row is unanswered. Raises 409, or returns.

    Fail-OPEN on an engine error: a broken skill YAML must not wedge every
    approval in the vault. The row keeps its ``annotated_item_needs_decision``
    audit flag either way, so the mark is still visible on the draft — it just
    isn't enforced when we can't read the spec that defines the question.
    """
    ingest = getattr(request.app.state, "receipt_ingest", None)
    if ingest is None:
        return
    result = await ingest.annotation_questions(txn_id)
    if result.error or not result.questions or not result.blocks_approval:
        return
    raise HTTPException(
        status_code=409,
        detail={
            "error": "unresolved_annotations",
            "message": (
                f"{len(result.questions)} row(s) on this receipt are marked by hand "
                "and need your decision before it can be approved."
            ),
            "items": [
                {
                    "item_id": q.item_id,
                    "description": q.description,
                    "amount": q.amount,
                    "annotation": q.annotation,
                }
                for q in result.questions
            ],
        },
    )


@router.get("/transactions/{txn_id}/annotations")
async def list_annotation_questions(request: Request, txn_id: str) -> dict:
    """Hand-made marks on this draft that still need the user's decision.

    Each question ships the options the receipt's own arithmetic permits, plus
    the evidence for why — the user answers against fact, not recollection.
    """
    ingest = _ingest(request)
    result = await ingest.annotation_questions(txn_id)
    if result.error == "not_found":
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if result.error:
        raise HTTPException(status_code=500, detail=result.error)
    return result.to_dict()


@router.post("/transactions/{txn_id}/annotations/{item_id}/resolve")
async def resolve_annotation(
    request: Request, txn_id: str, item_id: str, body: AnnotationResolveRequest,
) -> dict:
    """Record what the user says a mark on a row means, and act on it.

    The user's word is authoritative: this never re-reads the image. What each
    option DOES is defined by the ``item-annotation-resolve`` skill YAML, not
    here (Rule 12) — the route only carries the choice.
    """
    ingest = _ingest(request)
    result = await ingest.resolve_annotation(txn_id, item_id, body.option_id)
    if result.error == "not_found":
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if result.error == "item_not_found":
        raise HTTPException(status_code=404, detail=f"No such line item: {item_id}")
    if result.error == "not_a_draft":
        raise HTTPException(
            status_code=409,
            detail=f"Not a draft (status '{result.status}') — reopen it first.",
        )
    if result.error == "item_not_annotated":
        raise HTTPException(
            status_code=409, detail=f"Line item {item_id} carries no hand-made mark.",
        )
    if result.error == "unknown_option":
        raise HTTPException(
            status_code=400,
            detail=f"Unknown option '{body.option_id}' for this mark.",
        )
    if result.error.startswith("follow_up_capture_failed"):
        raise HTTPException(
            status_code=500,
            detail=(
                "That choice needs a follow-up reminder, and the reminder couldn't "
                "be saved — so I haven't applied it. Nothing changed. Otherwise "
                "you'd be told a refund is tracked when nothing is tracking it."
            ),
        )
    if result.error == "annotation_config_unavailable":
        raise HTTPException(
            status_code=503,
            detail=(
                "The item-annotation-resolve skill config could not be read, so "
                "I can't tell what that choice means. The row stays blocked."
            ),
        )
    if result.error:
        raise HTTPException(status_code=500, detail=result.error)
    invalidate_finance_summary_cache(request)
    return result.to_dict()


def _emit_trust_feedback_for_approval(request: Request, txn) -> dict:
    """Diff agent suggestions vs final state and feed Bayesian trust.

    Per-line: each item with ``category_source`` ∈ {merchant_default,
    merchant_history, llm} that survived to approval = ``good``. Each
    with ``category_source == "user_override"`` = ``needs_improvement``.
    Same logic for the transaction-level ``project_source``.

    Empty fields (the agent left them empty AND the user didn't fill them)
    produce NO signal — silence isn't a quality grade.

    Returns a summary dict for the API response so the UI can display
    "+3 good signals, +1 needs_improvement" if it wants to. Never raises;
    a missing trust service degrades to ``{"recorded": False}``.
    """
    summary = {"recorded": False, "good": 0, "needs_improvement": 0}
    trust = getattr(request.app.state, "trust_service", None)
    if trust is None:
        return summary
    # ``learned`` belongs here: a category or project the engine applied
    # because the user filed that line the same way before IS an agent
    # suggestion, and one the user accepted by approving. Leaving it out
    # (as it was until 2026-08-05) meant the loop that learns from the user
    # fed no signal back into how much the user trusts it — the strongest
    # suggestions were the only ones that never got graded.
    AGENT_SOURCES = {"merchant_default", "merchant_history", "llm", "learned"}
    USER_OVERRIDE_SOURCES = {"user_override"}
    try:
        # Per-line categories
        for item in txn.items or ():
            src = getattr(item, "category_source", "") or ""
            if src in AGENT_SOURCES:
                trust.record_feedback(
                    "Financial reports", "good", agent_key="bookkeeper",
                )
                summary["good"] += 1
            elif src in USER_OVERRIDE_SOURCES:
                trust.record_feedback(
                    "Financial reports", "needs_improvement", agent_key="bookkeeper",
                )
                summary["needs_improvement"] += 1
        # Transaction-level project
        proj_src = getattr(txn, "project_source", "") or ""
        if proj_src in AGENT_SOURCES:
            trust.record_feedback(
                "Financial reports", "good", agent_key="bookkeeper",
            )
            summary["good"] += 1
        elif proj_src in USER_OVERRIDE_SOURCES:
            trust.record_feedback(
                "Financial reports", "needs_improvement", agent_key="bookkeeper",
            )
            summary["needs_improvement"] += 1
        summary["recorded"] = (
            summary["good"] > 0 or summary["needs_improvement"] > 0
        )
    except Exception:
        log.exception("approve: trust feedback emission failed for %s", txn.txn_id)
    return summary


@router.post("/transactions/{txn_id}/reject")
async def reject_draft(request: Request, txn_id: str, body: RejectRequest) -> dict:
    """Mark a draft rejected. Does NOT consume budget; archived for audit."""
    ledger = _ledger(request)
    reader = _reader(request)
    writer = _writer(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if txn.status != TransactionStatus.DRAFT:
        raise HTTPException(
            status_code=409,
            detail=f"Only drafts can be rejected (current status: {txn.status.value})",
        )
    ok = await ledger.update_transaction_status(txn_id, TransactionStatus.REJECTED)
    if not ok:
        raise HTTPException(status_code=500, detail="ledger update failed")
    # Mirror the rejection into the rejected/ markdown trail, then remove
    # the pending/ working copy (2026-08-14) — but ONLY once the audit copy
    # landed. An unreadable pending file is left in place: removing a file
    # we could not copy would destroy the only version of it.
    draft = read_draft(reader, txn_id)
    if draft is not None:
        try:
            archive_rejected_draft(writer, draft, reason=body.reason)
        except Exception:
            log.exception("reject: rejected/ markdown write failed for %s", txn_id)
        else:
            paths = _vault_paths(request)
            if paths is not None:
                remove_pending_draft(paths, txn_id)
    # Reject removes the draft from the pending count.
    invalidate_finance_summary_cache(request)
    return {"ok": True, "txn_id": txn_id, "status": "rejected"}


@router.get("/status-vocabulary")
async def status_vocabulary(request: Request) -> dict:
    """Settlement vocabulary — payment states + the SUGGESTED tag list.

    The tag list is strategy, so it lives in
    ``finance/transaction-status/config/status.yaml`` and is served from there
    rather than hardcoded in the UI (Rule 12). It is a suggestion list, never a
    schema: the picker offers these, and anything the user types is saved
    verbatim.

    The payment states ARE a closed enum — they map to stored values and adding
    one is a migration — so they come from the enum itself rather than YAML,
    which also means this endpoint cannot drift from what the DB accepts.
    """
    # arch:bounded-by-domain — a fixed enum plus a short suggestion list; there
    # is nothing to paginate and no limit parameter to lie about.
    suggested_tags: list[str] = []
    grace_days = 0
    # `state.skills` is the name main.py assigns. The `skill_loader` fallback
    # this used to carry is gone: nothing ever assigned that name, so it could
    # only ever be None, and keeping it alive is what let the drift spread to
    # four other routes (see tests/arch/test_app_state_names.py).
    loader = getattr(request.app.state, "skills", None)
    if loader is not None:
        try:
            cfg = loader.load_skill_config_file("transaction-status", "status.yaml")
            if isinstance(cfg, dict):
                raw_tags = cfg.get("suggested_tags")
                if isinstance(raw_tags, list):
                    suggested_tags = [
                        str(t).strip() for t in raw_tags if str(t).strip()
                    ]
                raw_grace = cfg.get("overdue_grace_days")
                if isinstance(raw_grace, int) and raw_grace >= 0:
                    grace_days = raw_grace
        except Exception:
            # A missing or malformed skill config costs the user their tag
            # SUGGESTIONS, never their ability to tag — the picker just opens
            # empty and free text still works.
            log.debug("status vocabulary: skill config unreadable", exc_info=True)
    return {
        "payment_statuses": [s.value for s in PaymentStatus],
        "suggested_tags": suggested_tags,
        "overdue_grace_days": grace_days,
    }


@router.post("/transactions/{txn_id}/payment")
async def update_payment(
    request: Request, txn_id: str, body: PaymentUpdateRequest,
) -> dict:
    """Record settlement state — did the money actually move, and when.

    Separate from the draft→verified lifecycle on purpose: approving a RECORD
    and paying a BILL are different acts, and a ledger that conflates them
    cannot answer "what do I still owe".
    """
    ledger = _ledger(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")

    if body.payment_status is not None:
        try:
            PaymentStatus(body.payment_status)
        except ValueError:
            allowed = ", ".join(repr(s.value) for s in PaymentStatus)
            raise HTTPException(
                status_code=400,
                detail=f"Unknown payment_status {body.payment_status!r}. Allowed: {allowed}",
            ) from None

    # Dates the user typed. Each is optional and "" legitimately CLEARS
    # (unpaid has no paid_date), but a non-empty value must be a real
    # calendar day — these drive the computed `overdue` read and the
    # "what do I still owe" answer.
    for _field, _value in (
        ("paid_date", body.paid_date),
        ("due_date", body.due_date),
        ("reconciled_date", body.reconciled_date),
    ):
        if _value is not None:
            _validate_user_date(_value, field=_field, allow_empty=True)

    ok = await ledger.patch_payment_fields(
        txn_id,
        payment_status=body.payment_status,
        # The user said this, so it is never overwritten by inference later.
        payment_status_source=("user" if body.payment_status is not None else None),
        paid_date=body.paid_date,
        paid_amount=body.paid_amount,
        due_date=body.due_date,
        reconciled=body.reconciled,
        reconciled_date=body.reconciled_date,
        reimbursable=body.reimbursable,
        reimbursed=body.reimbursed,
        tags=body.tags,
    )
    if not ok:
        raise HTTPException(status_code=500, detail="ledger update failed")

    updated = await ledger.get_transaction(txn_id)
    # Rule 13 — a hand-set payment state is exactly the kind of user action the
    # agent must know about; it changes what "outstanding" means next time it
    # is asked.
    activity = _activity(request)
    if activity is not None and updated is not None:
        try:
            activity.log(
                category="finance",
                action="payment_status_set",
                summary=(
                    f"Payment state for {updated.merchant_slug or txn_id}: "
                    f"{updated.payment_status.value or 'unknown'}"
                ),
                details={
                    "txn_id": txn_id,
                    "payment_status": updated.payment_status.value,
                    "paid_date": updated.paid_date,
                    "paid_amount": updated.paid_amount,
                    "reconciled": updated.reconciled,
                    "reimbursable": updated.reimbursable,
                    "reimbursed": updated.reimbursed,
                    "tags": list(updated.tags),
                },
                importance="medium",
            )
        except Exception:
            log.debug("payment activity record failed for %s", txn_id, exc_info=True)

    _uskip, _uhours = _category_ctx(request)
    invalidate_finance_summary_cache(request)
    transaction = (
        _transaction_to_dict(
            updated, include_items=True, skip_phrases=_uskip,
            settled_after_hours=_uhours,
        )
        if updated is not None else None
    )
    if transaction is not None:
        await _overlay_extraction_models(request, [transaction])
    return {
        "ok": True,
        "txn_id": txn_id,
        "transaction": transaction,
    }


@router.post("/transactions")
async def create_manual_transaction(
    request: Request, body: CreateTransactionRequest,
) -> dict:
    """Record a transaction the user typed in, with NO source document.

    The gap this closes: every transaction had to arrive as a receipt through
    /ingest, so cash handed to a person — the case with no paper at all — could
    not be recorded at all.

    It lands ``verified``, not ``draft``. The approval gate exists to review
    what a MODEL extracted; asking someone to approve their own typing is empty
    ceremony, and leaving it in the pending queue would misreport how much
    review work is actually waiting.
    """
    import uuid
    from datetime import UTC, datetime

    ledger = _ledger(request)
    merchants = _merchants(request)
    writer = _writer(request)

    merchant_name = (body.merchant or "").strip()
    if not merchant_name:
        raise HTTPException(status_code=400, detail="merchant is required")
    total = _normalize_amount(body.total)
    if not total or total in ("0.00", "0"):
        raise HTTPException(
            status_code=400,
            detail="total is required and must be non-zero",
        )
    txn_date = (body.txn_date or "").strip() or datetime.now(UTC).strftime("%Y-%m-%d")
    if body.payment_status:
        try:
            PaymentStatus(body.payment_status)
        except ValueError:
            allowed = ", ".join(repr(s.value) for s in PaymentStatus)
            raise HTTPException(
                status_code=400,
                detail=f"Unknown payment_status {body.payment_status!r}. Allowed: {allowed}",
            ) from None

    # Bind the merchant through the SAME path a typed correction uses, so a
    # manual entry for an existing vendor lands on that vendor rather than
    # minting a near-duplicate — and is NOT stamped merchant_auto_created,
    # because the user chose it (see ReceiptIngest._bind_merchant).
    match = await merchants.resolve(merchant_name)
    if match is not None:
        merchant_slug = match.merchant_slug
        if (
            merchant_name.lower() != match.canonical_name.lower()
            and merchant_name not in match.aliases
        ):
            try:
                await merchants.add_alias(merchant_slug, merchant_name)
            except Exception:
                log.debug("manual entry: add_alias failed", exc_info=True)
    else:
        merchant_slug = await merchants.upsert_merchant(canonical_name=merchant_name)
        if not merchant_slug:
            raise HTTPException(
                status_code=400,
                detail=f"Could not create a merchant from {merchant_name!r}",
            )

    txn_id = uuid.uuid4().hex[:12]
    if body.items:
        items = tuple(
            LineItem(
                item_id=uuid.uuid4().hex[:12],
                description=(it.description or "").strip(),
                quantity=it.quantity,
                unit_price=it.unit_price,
                amount=_normalize_amount(it.amount),
                category_slug=it.category_slug or body.category_slug,
                project_slug=it.project_slug or body.project_slug,
                notes=it.notes,
                category_source="user",
                project_source="user" if (it.project_slug or body.project_slug) else "",
            )
            for it in body.items
        )
    else:
        # No itemisation for a paperless entry is the NORMAL case ("500 to
        # Erik"). Synthesize one line carrying the whole amount so every
        # category/project report that walks line items still sees it, rather
        # than silently omitting hand-entered spend.
        items = (
            LineItem(
                item_id=uuid.uuid4().hex[:12],
                description=(body.notes or "").strip() or merchant_name,
                amount=total,
                category_slug=body.category_slug,
                project_slug=body.project_slug,
                category_source="user" if body.category_slug else "",
                project_source="user" if body.project_slug else "",
            ),
        )

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S%z")
    txn = Transaction(
        txn_id=txn_id,
        txn_date=txn_date,
        merchant_slug=merchant_slug,
        currency=(body.currency or "").strip().upper(),
        total=total,
        tax=_normalize_amount(body.tax) if body.tax else "0.00",
        project_slug=body.project_slug,
        status=TransactionStatus.VERIFIED,
        items=items,
        payment_method=body.payment_method,
        # Empty by construction — this is the "no document" path. Anything
        # downstream that keys off a source file must tolerate that, and the
        # model already documents content_hash as "empty for manual entries".
        source_file="",
        content_hash="",
        notes=body.notes,
        created_at=now,
        verified_at=now,
        document_type=body.document_type,
        due_date=body.due_date,
        project_source="user" if body.project_slug else "",
        payment_status=PaymentStatus(body.payment_status or ""),
        payment_status_source="user" if body.payment_status else "",
        paid_date=body.paid_date,
        paid_amount=body.paid_amount,
        reimbursable=body.reimbursable,
        tags=tuple(t.strip() for t in body.tags if t and t.strip()),
        audit_flags=("manual_entry",),
    )
    await ledger.commit_transaction(txn)
    try:
        write_transaction(writer, txn)
    except Exception:
        # The ledger row is the source of truth; the markdown is its mirror.
        # A failed mirror must not lose the user's entry.
        log.exception("manual entry: transaction markdown write failed for %s", txn_id)

    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="finance",
                action="manual_transaction_created",
                summary=(
                    f"Recorded a manual transaction: {merchant_name} "
                    f"{total} {txn.currency}".strip()
                ),
                details={
                    "txn_id": txn_id,
                    "merchant_slug": merchant_slug,
                    "total": total,
                    "currency": txn.currency,
                    "payment_method": txn.payment_method,
                    "payment_status": txn.payment_status.value,
                    "has_document": False,
                },
                importance="medium",
            )
        except Exception:
            log.debug("manual entry activity record failed", exc_info=True)

    _vskip, _vhours = _category_ctx(request)
    invalidate_finance_summary_cache(request)
    transaction = _transaction_to_dict(
        txn, include_items=True, skip_phrases=_vskip,
        settled_after_hours=_vhours,
    )
    await _overlay_extraction_models(request, [transaction])
    return {
        "ok": True,
        "txn_id": txn_id,
        "transaction": transaction,
    }


# ────────────────────────────────────────────────────────────────────
# Update / delete
# ────────────────────────────────────────────────────────────────────
@router.put("/transactions/{txn_id}")
async def update_transaction(
    request: Request, txn_id: str, body: UpdateTransactionRequest,
) -> dict:
    """Update line-item fields and/or transaction-level project + notes.

    Phase 2: ``project_slug``/``notes`` at the transaction level are now
    persisted via ``update_transaction_meta``. The UI's user-edit path
    additionally passes ``project_source`` / ``category_source`` so the
    approval flow can distinguish user overrides from agent suggestions
    when computing Bayesian trust feedback.

    A USER-sourced ``project_slug`` additionally CASCADES onto the lines
    nobody has decided (see ``cascade_project_to_unowned_items``), and the
    response reports ``items_cascaded`` so the caller can say how many
    moved. Sending ``items`` suppresses the cascade — editing one line's
    project is a statement about that line, not about the receipt.
    """
    ledger = _ledger(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    items_updated = 0
    for entry in body.items:
        if not entry.item_id:
            continue
        if await ledger.update_line_item(
            entry.item_id,
            category_slug=entry.category_slug,
            project_slug=entry.project_slug,
            tax_deductible=entry.tax_deductible,
            notes=entry.notes,
            category_source=entry.category_source,
            project_source=entry.project_source,
            description=entry.description,
            item_code=entry.item_code,
        ):
            items_updated += 1
    if body.txn_type is not None:
        from agntspace.finance.types import TXN_TYPES

        if body.txn_type not in TXN_TYPES:
            raise HTTPException(
                status_code=422,
                detail=f"txn_type must be one of {', '.join(TXN_TYPES)}",
            )
    # WHEN it happened. Validated as a real calendar day BEFORE anything is
    # written: this value picks the folder the record is filed under and the
    # period every report groups it by, so a shape-only check is not enough.
    new_date = ""
    old_date = (txn.txn_date or "").strip()
    if body.txn_date is not None:
        new_date = _validate_user_date(body.txn_date, field="txn_date", allow_empty=False)
    date_changed = bool(new_date) and new_date != old_date

    meta_updated = False
    if (
        body.project_slug is not None
        or body.notes is not None
        or body.project_source is not None
        or body.txn_type is not None
        or date_changed
    ):
        meta_updated = await ledger.update_transaction_meta(
            txn_id,
            project_slug=body.project_slug,
            project_source=body.project_source,
            notes=body.notes,
            txn_type=body.txn_type,
            txn_date=new_date if date_changed else None,
        )

    # Re-mirror to markdown, and relocate when the month changed. The ledger
    # row is the source of truth (Rule 1), but the mirror's PATH encodes
    # YYYY-MM — leaving the old file behind would show one purchase filed
    # under two months, and `read_transaction`'s id-based fallback scan could
    # return either. Write the new path first: a crash between the two leaves
    # a recoverable duplicate rather than no record at all.
    if date_changed and meta_updated:
        await _remirror_transaction(request, ledger, txn_id, old_date=old_date)
        # The row moved between reporting periods — every cached total that
        # spans either month is now wrong.
        invalidate_finance_summary_cache(request)
        activity = _activity(request)
        if activity is not None:
            try:
                activity.log(
                    category="finance",
                    action="transaction_date_corrected",
                    summary=(
                        f"Corrected the date on {txn.merchant_slug or txn_id}: "
                        f"{old_date or '(none)'} → {new_date}"
                    ),
                    details={
                        "txn_id": txn_id,
                        "merchant_slug": txn.merchant_slug,
                        "old_date": old_date,
                        "new_date": new_date,
                        "period_changed": old_date[:7] != new_date[:7],
                    },
                    importance="medium",
                )
            except Exception:
                log.debug("date-correction activity record failed", exc_info=True)
    # A person setting the receipt-level project has made a DECISION, and it
    # supersedes every line the engine merely guessed at. Without this the
    # header reads `boalife-felicia` while the line still says
    # `beneteau-first-45` from a learned suggestion — and because analytics
    # attributes a line to its OWN project first, the money keeps going to
    # the project the user just rejected. Lines the user set themselves are
    # untouched: that is the split receipt, and "Apply to all" is the
    # deliberate way to overwrite those.
    items_cascaded = 0
    if (
        body.project_slug is not None
        and body.project_source in USER_DECIDED_SOURCES
        and not body.items  # an explicit per-line edit is not a header change
    ):
        items_cascaded = await ledger.cascade_project_to_unowned_items(
            txn_id, body.project_slug,
        )
    if meta_updated and (body.txn_type is not None or items_cascaded):
        invalidate_finance_summary_cache(request)
    # Rule 1: markdown is a CONTINUOUSLY materialized export, so any change to
    # the row re-writes the file. Previously only the date path did, and every
    # other edit through this route — a line's project, category, description
    # or article number, and the header cascade — left the Obsidian-visible
    # mirror behind. Skipped when the date branch already re-mirrored above.
    if not (date_changed and meta_updated) and (
        items_updated or meta_updated or items_cascaded
    ):
        await _remirror_transaction(request, ledger, txn_id)
    return {
        "ok": True,
        "txn_id": txn_id,
        "items_updated": items_updated,
        "meta_updated": meta_updated,
        "items_cascaded": items_cascaded,
        # Echo what the date actually became so the caller renders the stored
        # value, never its own optimistic guess.
        "txn_date": (new_date if date_changed else old_date),
        "date_changed": date_changed,
    }


async def _remirror_transaction(
    request: Request, ledger, txn_id: str, *, old_date: str = "",
) -> None:
    """Re-write a VERIFIED transaction's markdown mirror from the ledger row.

    Rule 1: the SQLite row is the source of truth and the markdown is a
    CONTINUOUSLY MATERIALIZED export — "one-way SQL→markdown write on every
    change" — so the Obsidian-visible tree is always current. Only the date
    path honoured that; a line-item edit (project, category, description,
    article number) changed the row and left the file behind. Measured: after
    correcting an article number through the API the ledger read
    ``CMP3855411ANOD`` while ``transactions/2026-06/*.md`` still said
    ``CMP885441ANOD``.

    Verified rows only. ``write_transaction`` writes the
    ``transactions/YYYY-MM/`` tree; calling it for a draft would mint a file
    for a record the user has not approved.

    ``old_date`` relocates the mirror when the month changed: the PATH encodes
    YYYY-MM, so leaving the old file behind shows one purchase filed under two
    months and ``read_transaction``'s id-based fallback scan could return
    either. New path first — a crash between the two leaves a recoverable
    duplicate rather than no record.

    Never raises into the caller: the ledger already holds the truth, so a
    mirror failure is a stale FILE, not lost data. It is logged loudly because
    a silently stale mirror is exactly what this function exists to prevent.
    """
    fresh = await ledger.get_transaction(txn_id)
    if fresh is None or getattr(fresh, "status", "") != "verified":
        return
    try:
        # Off the event loop: `write_transaction` is synchronous and drags the
        # mirror hooks with it (CLAUDE.md — every vault write in an `async def`
        # goes through the async primitives or a worker thread).
        await asyncio.to_thread(write_transaction, _writer(request), fresh)
    except Exception:
        log.exception("markdown re-mirror failed for %s", txn_id)
        return
    if old_date and old_date[:7] != (fresh.txn_date or "")[:7]:
        paths = getattr(request.app.state, "vault_paths", None)
        if paths is not None:
            remove_transaction_markdown(paths, txn_id=txn_id, txn_date=old_date)


class AssignLineItemProjectRequest(BaseModel):
    """Body for ``POST /line-items/assign-project`` — one decision, N lines."""

    item_ids: list[str] = []
    # "" is a real answer, not a missing one: it records "this line belongs to
    # no project". Absent from the body entirely is a 422 — see the route.
    project_slug: str = ""


@router.post("/line-items/assign-project")
async def assign_line_item_project(
    request: Request, body: AssignLineItemProjectRequest,
) -> dict:
    """Point N individual LINE ITEMS at one project.

    The line-level counterpart to the per-receipt bulk flow, and it exists
    because the per-receipt flow structurally cannot reach these rows: a
    receipt with two lines on a project and one line blank is not an
    unattributed RECEIPT, so the sweep skips it, and the blank line stays
    invisible to every project view. 4,476 line items on the live vault have no
    project; the question that surfaced them was "why is this list not
    complete?".

    Sending ``project_slug: ""`` CLEARS — recording that these lines belong to
    no project, which is a decision and is stamped as one. The engine's own
    guesses are replaced; provenance (fill vs correction) is decided per item
    inside the ledger so every caller records it identically.

    Rule 20: ``assigned``/``cleared``/``unchanged``/``missing`` are true counts
    of what actually happened, not the length of the request.
    """
    ids = [i.strip() for i in body.item_ids if i and i.strip()]
    if not ids:
        raise HTTPException(
            status_code=422,
            detail="item_ids is required — name the line items to attribute",
        )
    target = (body.project_slug or "").strip()

    ledger = _ledger(request)
    result = await ledger.assign_project_to_items(ids, target)

    # A line's project is what analytics attributes its money to, so every
    # cached per-project and per-period figure just moved.
    if result["assigned"] or result["cleared"]:
        invalidate_finance_summary_cache(request)
    # Rule 1: the markdown mirror is materialized on every change, so the
    # Obsidian-visible tree does not drift. Only the receipts that actually
    # changed — `txn_ids` excludes rows that were already on the target.
    for changed_txn in result.pop("txn_ids", ()):
        await _remirror_transaction(request, ledger, changed_txn)
    return {"ok": True, "project_slug": target, "requested": len(ids), **result}


class ReassignMerchantRequest(BaseModel):
    """Body for ``PUT /transactions/{txn_id}/merchant`` — move ONE row."""

    merchant_slug: str


@router.put("/transactions/{txn_id}/merchant")
async def reassign_transaction_merchant(
    request: Request, txn_id: str, body: ReassignMerchantRequest,
) -> dict:
    """Re-point ONE transaction at a different merchant.

    The single-row counterpart to ``POST /merchants/merge``, and the reason
    both must exist: merge is all-or-nothing (``retag_merchant`` moves EVERY
    row and folds the source's name into the survivor's aliases), which is
    right when two records are the same shop and catastrophic when only one
    receipt was misattributed. Without this route a user who spots one wrong
    row can only merge two whole merchants — moving rows that were correct and
    teaching the resolver an alias that is a lie.

    Drafts already have a path (``PATCH /transactions/{txn_id}/draft`` re-reads
    ``merchant_raw`` and re-resolves it); this one takes a KNOWN slug and is
    what verified rows had no answer for at all.

    Deliberately refuses an empty ``merchant_slug``. "Unresolved" is a real
    state for a freshly-extracted draft, but arriving at it by hand on a
    verified row makes the transaction unfindable by merchant with no way back
    — and clearing is not what anyone means by "this is the wrong merchant".
    """
    target = (body.merchant_slug or "").strip()
    if not target:
        raise HTTPException(
            status_code=422,
            detail="merchant_slug is required — pick the merchant this "
                   "transaction actually belongs to",
        )
    ledger = _ledger(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if await _merchants(request).get(target) is None:
        raise HTTPException(status_code=404, detail=f"unknown merchant: {target}")

    previous = txn.merchant_slug or ""
    if previous == target:
        return {
            "ok": True, "txn_id": txn_id, "from": previous, "to": target,
            "changed": False,
        }
    if not await ledger.update_transaction_meta(
        txn_id,
        merchant_slug=target,
        # Reached only from a person choosing a merchant — the per-row
        # "Change merchant" control and the one-by-one assign dialog.
        merchant_source=MERCHANT_SOURCE_USER,
    ):
        raise HTTPException(
            status_code=500, detail=f"Could not re-point transaction {txn_id}",
        )
    # `top_merchants` is a summary field (summary.py), so a row moving between
    # merchants changes the cached dashboard figures for every period.
    invalidate_finance_summary_cache(request)
    return {
        "ok": True, "txn_id": txn_id, "from": previous, "to": target,
        "changed": True,
    }


class RetypeRequest(BaseModel):
    """Bulk money-flow reclassification. At least one filter is REQUIRED —
    a blanket retype of the whole ledger is a typo, not an intent."""

    txn_type: str
    category_slug: str = ""
    merchant_slug: str = ""
    project_slug: str = ""
    search: str = ""
    dry_run: bool = True


@router.post("/transactions/retype")
async def retype_transactions(request: Request, body: RetypeRequest) -> dict:
    """Reclassify every matching transaction's money-flow type in one pass.

    The practical path for historical corrections: a bulk-imported ledger
    lands with loan payments and salary rows all typed ``expense``, and
    retagging thousands of rows one by one is not a real workflow.
    ``dry_run`` (the default) reports what WOULD change; ``dry_run=false``
    applies it. User-initiated → Rule 13 activity event.
    """
    from agntspace.finance.types import TXN_TYPES

    if body.txn_type not in TXN_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"txn_type must be one of {', '.join(TXN_TYPES)}",
        )
    if not (body.category_slug or body.merchant_slug or body.project_slug or body.search):
        raise HTTPException(
            status_code=422,
            detail="At least one filter (category_slug / merchant_slug / "
                   "project_slug / search) is required — refusing a blanket retype.",
        )
    ledger = _ledger(request)
    matches = await ledger.list_transactions(
        merchant_slug=body.merchant_slug,
        project_slug=body.project_slug,
        category_slug=body.category_slug,
        search=body.search,
        limit=1_000_000,
    )
    to_change = [
        t for t in matches
        if (getattr(t, "txn_type", "expense") or "expense") != body.txn_type
    ]
    if body.dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "would_change": len(to_change),
            "already_typed": len(matches) - len(to_change),
            "sample_txn_ids": [t.txn_id for t in to_change[:10]],
        }
    changed = 0
    for t in to_change:
        if await ledger.update_transaction_meta(t.txn_id, txn_type=body.txn_type):
            changed += 1
    invalidate_finance_summary_cache(request)
    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="transactions_retyped",
                summary=(
                    f"Reclassified {changed} transaction(s) as {body.txn_type}"
                ),
                details={
                    "txn_type": body.txn_type,
                    "category_slug": body.category_slug,
                    "merchant_slug": body.merchant_slug,
                    "project_slug": body.project_slug,
                    "search": body.search,
                    "changed": changed,
                    "via": "ui",
                },
                importance="medium",
            )
        except Exception:
            log.debug("activity log failed for retype", exc_info=True)
    return {
        "ok": True,
        "dry_run": False,
        "changed": changed,
        "already_typed": len(matches) - len(to_change),
    }


@router.post("/transactions/{txn_id}/suggest")
async def suggest_for_draft(
    request: Request, txn_id: str, body: SuggestRequest = SuggestRequest(),
) -> dict:
    """Manually re-trigger the SuggestionEngine for a draft.

    Idempotent: existing suggestions and user values are preserved (only
    empty + non-user-source fields get filled). Useful when (a) the
    auto-fire pass after ingest didn't run yet OR failed, or (b) the
    user wants to re-suggest after editing the merchant or projects list.

    Returns the SuggestionEngine result dict so callers can see what was
    applied (per-line categories + transaction-level project, plus skip
    reasons). Synchronous: waits for both Layer A + Layer B to complete
    so the UI can render fresh state immediately.
    """
    engine = getattr(request.app.state, "suggestion_engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Suggestion engine not wired.")
    ledger = _ledger(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if txn.status.value != "draft":
        raise HTTPException(
            status_code=409,
            detail=f"Suggestions only apply to drafts (current status: {txn.status.value})",
        )
    result = await engine.suggest_all(txn_id, model=body.model, commit=body.commit)
    return {"ok": True, **result}


@router.post("/transactions/{txn_id}/split")
async def split_draft(request: Request, txn_id: str) -> dict:
    """Split ONE image that holds SEVERAL receipts into one draft per receipt.

    The card's "Split image" button (owner ask 2026-08-16: three receipts,
    two merchants, one photo → one merged draft). Re-runs the multi-receipt
    detector on the draft's source image, FORCING past the auto-split
    thresholds because the user has asked; on >= 2 usable regions each crop
    is ingested as its own draft (full pipeline — merchant, VAT, self-heal,
    categorize) and the merged draft is marked REJECTED with an audit copy,
    never deleted. On any refusal the merged draft is left untouched, so a
    split that cannot happen never costs the receipt the user already has.
    """
    ingest = _ingest(request)
    result = await ingest.split_draft(txn_id)
    if result.error:
        err = result.error
        if err == "not_found":
            raise HTTPException(status_code=404, detail=f"Draft not found: {txn_id}")
        if err == "not_a_draft":
            raise HTTPException(
                status_code=409,
                detail=f"Only drafts can be split (current status: {result.status}). Reopen it first.",
            )
        if err in ("ledger_unavailable", "vault_paths_unavailable"):
            raise HTTPException(status_code=503, detail=f"Finance service not fully wired: {err}")
        if err in ("no_source_file", "source_unresolvable", "source_missing") or err.startswith("unsupported_filetype"):
            raise HTTPException(
                status_code=422,
                detail="This draft has no image to split — Split works on receipt PHOTOS, not PDFs or manual entries.",
            )
        if err == "not_splittable":
            raise HTTPException(status_code=422, detail={"code": "not_splittable", "message": result.reason})
        raise HTTPException(status_code=500, detail={"code": err, "message": result.reason or err})

    # Mirror the parent's rejection into rejected/ + drop its pending copy —
    # the same trail `reject_draft` leaves, so the audit reads "rejected
    # because split into N", not "vanished".
    reader = _reader(request)
    writer = _writer(request)
    parent = read_draft(reader, txn_id) if reader is not None else None
    if parent is not None:
        try:
            archive_rejected_draft(
                writer, parent,
                reason=f"split into {len(result.drafts)} receipts: {', '.join(d.draft_id for d in result.drafts)}",
            )
        except Exception:
            log.exception("split: rejected/ markdown write failed for %s", txn_id)
        else:
            paths = _vault_paths(request)
            if paths is not None:
                remove_pending_draft(paths, txn_id)
    invalidate_finance_summary_cache(request)
    return result.to_dict()


@router.post("/transactions/{txn_id}/unsplit")
async def unsplit_draft(request: Request, txn_id: str) -> dict:
    """UNDO a multi-receipt split: restore the merged draft, retire its children.

    Hardening #2 (2026-08-16) — the symmetric operation Rule 29 wants. Before
    this, a wrong split meant rejecting N children by hand and re-sending the
    photo. Refuses (409 ``child_verified``) when any child was already
    approved: an undo that quietly rejected a decision would destroy it —
    reopen that child first. Children that are drafts are marked REJECTED
    (reason ``unsplit``, audit copy kept); the parent goes back to DRAFT and
    its pending/ working copy is re-materialised, exactly as reopen does.
    """
    ingest = _ingest(request)
    result = await ingest.unsplit_draft(txn_id)
    if result.error:
        err = result.error
        if err == "not_found":
            raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
        if err == "parent_not_rejected":
            raise HTTPException(
                status_code=409,
                detail={"code": err, "message": f"Only a split-and-rejected draft can be un-split (current status: {result.status})."},
            )
        if err in ("child_verified", "no_children", "no_lineage"):
            raise HTTPException(status_code=409, detail={"code": err, "message": result.reason})
        if err == "ledger_unavailable":
            raise HTTPException(status_code=503, detail="Finance ledger not wired")
        raise HTTPException(status_code=500, detail={"code": err, "message": result.reason or err})

    ledger = _ledger(request)
    reader = _reader(request)
    writer = _writer(request)
    paths = _vault_paths(request)
    # Re-materialise the parent's pending/ working copy (status=draft ⟺ a
    # pending file exists), and leave an audit copy for each retired child.
    try:
        row = await ledger.get_transaction(txn_id)
        if writer is not None and row is not None:
            write_draft(writer, draft_from_transaction(row))
    except Exception:
        log.exception("unsplit: pending/ re-materialise failed for %s", txn_id)
        row = None
    try:
        parent_short = (row.content_hash or "")[:12] if row is not None else ""
        children = await ledger.split_children(parent_short) if parent_short else []
        for cid, st in children:
            if cid == txn_id or st != TransactionStatus.REJECTED.value:
                continue
            child = read_draft(reader, cid) if reader is not None else None
            if child is not None:
                try:
                    archive_rejected_draft(writer, child, reason=f"unsplit: merged draft {txn_id} restored")
                except Exception:
                    log.exception("unsplit: rejected/ markdown write failed for child %s", cid)
                else:
                    if paths is not None:
                        remove_pending_draft(paths, cid)
    except Exception:
        log.exception("unsplit: child audit copies failed for %s", txn_id)
    invalidate_finance_summary_cache(request)
    out = result.to_dict()
    out["restored"] = txn_id
    return out


@router.post("/transactions/{txn_id}/reextract")
async def reextract_draft(
    request: Request, txn_id: str, body: ReextractRequest = ReextractRequest(),
) -> dict:
    """Re-run extraction on an existing pending draft's receipt, in place.

    Use case: a draft was flagged (e.g. "totals don't add up" because a
    discount/promo row was misread as a positive product line) and the user
    wants the model to re-read the SAME attached receipt — now with the
    discount-aware prompt + the deterministic discount-sign repair active.
    Preserves the ``draft_id``; the pending markdown AND the ledger row are
    replaced in place. The original draft is left untouched if the re-read
    fails or the row changed underneath us — re-extract only improves.

    Optional ``model`` body field routes this re-read to a chosen vision
    model (the picker). Empty = the configured receipt-vision default.
    """
    ingest = _ingest(request)
    result = await ingest.reextract_draft(txn_id, model=body.model, commit=body.commit)

    if result.error or result.failure:
        err = result.error
        if err == "not_found":
            raise HTTPException(status_code=404, detail=f"Draft not found: {txn_id}")
        if err == "not_a_draft":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Only drafts can be re-extracted (current status: "
                    f"{result.status}). Reopen it first."
                ),
            )
        if err in ("ledger_unavailable", "vault_paths_unavailable"):
            raise HTTPException(
                status_code=503, detail=f"Finance service not fully wired: {err}",
            )
        if err == "ledger_replace_refused":
            raise HTTPException(
                status_code=409,
                detail=(
                    "Draft changed during re-extract (approved or removed) — "
                    "reload and retry."
                ),
            )
        if err == "empty_draft_id":
            raise HTTPException(status_code=400, detail="draft id is required")
        if (
            err in ("no_source_file", "source_unresolvable", "source_missing")
            or err.startswith("unsupported_filetype")
        ):
            raise HTTPException(
                status_code=422,
                detail=(
                    "The receipt file for this draft is missing or unreadable — "
                    "re-drop the original to /finance/inbox to ingest it fresh."
                ),
            )
        if result.failure is not None:
            # The model couldn't re-read the file; surface the structured
            # failure (kind + reason + suggested_action) so the UI can guide
            # the user. The draft was left untouched.
            raise HTTPException(status_code=422, detail=result.to_dict())
        # unexpected:* or any other engine-side error
        raise HTTPException(status_code=500, detail=err)

    # Success — totals may now reconcile, so the row's effect on period
    # totals can change; invalidate the dashboard summary cache.
    invalidate_finance_summary_cache(request)
    return result.to_dict()


@router.get("/vision-models")
async def list_vision_models(request: Request) -> dict:
    """Installed vision-capable models for the re-extract picker + the
    current receipt-extraction default.

    Local-mode focused: the picker's real options are the installed Ollama
    vision models (a model whose family declares ``vision: reliable`` in
    capabilities.yaml). ``default`` is what a no-model re-extract uses today
    (the YAML ``receipt_vision_model`` when it applies, else the general
    auto-route, else the active model). ``free_default`` is that YAML model
    plus whether Ollama has it and the pull command — receipt photos use it
    for free once it is installed, including in cloud mode. Pure read —
    never raises; returns empty lists on any failure so the UI degrades to
    "current model only".
    """
    from agntspace.infra.config import get_settings
    from agntspace.llm.factory import (
        _best_vision_family,
        _installed_ollama_models,
        _load_vision_capable_families,
        _resolve_ollama_vision_model,
    )

    settings = get_settings()
    skills_dir = getattr(settings, "skills_dir", None)
    mode = getattr(settings.llm, "mode", "") or ""
    active_model = (
        getattr(settings.llm, "local_model", "") if mode == "local"
        else getattr(settings.llm, "cloud_model", "")
    ) or ""

    # Installed vision-capable models (the picker's options).
    families = _load_vision_capable_families(skills_dir)
    installed: list[str] = []
    try:
        for name, _size in _installed_ollama_models():
            if _best_vision_family(name, families):
                installed.append(name)
    except Exception:
        installed = []

    # Receipt-extraction default: explicit YAML knob → general auto-route →
    # active model.
    ingest = getattr(request.app.state, "receipt_ingest", None)
    receipt_default = ""
    if ingest is not None:
        try:
            receipt_default = ingest._resolve_receipt_vision_model()  # noqa: SLF001
        except Exception:
            receipt_default = ""
    if not receipt_default:
        try:
            routed = _resolve_ollama_vision_model(skills_dir, active_model)
            # strip the ollama/ prefix for display parity with `installed`
            receipt_default = (routed or "").split("/", 1)[-1]
        except Exception:
            receipt_default = ""

    # Free local default (models.yaml ollama.receipt_vision_model). Present
    # even when it is not what `default` resolved to — the picker tells the
    # user the one pull command that makes receipt photos free.
    free_model = ""
    free_installed = False
    free_command = ""
    if ingest is not None and hasattr(ingest, "free_vision_default_status"):
        try:
            status = ingest.free_vision_default_status()
        except Exception:
            status = {}
        if isinstance(status, dict):
            free_model = str(status.get("model") or "")
            free_installed = bool(status.get("installed"))
            free_command = str(status.get("command") or "")

    return {
        "default": receipt_default or active_model,
        "installed": installed,
        "active_model": active_model,
        "mode": mode,
        # Cloud default models are vision-capable; surface the active cloud
        # model as the implicit cloud option. None in local mode.
        "cloud": active_model if (mode and mode != "local") else None,
        "free_default": free_model,
        "free_default_installed": free_installed,
        "free_default_command": free_command,
    }


@router.post("/transactions/{txn_id}/repair-discounts")
async def repair_draft_discounts(request: Request, txn_id: str) -> dict:
    """Reconcile a misread discount on a draft IN PLACE — no image re-read.

    The right retroactive fix when a draft's STRUCTURE is correct but a
    discount line was transcribed with the wrong sign (a ``+`` line that
    should be ``-``, leaving "totals don't add up"). Operates on the draft's
    already-extracted line items, so a weaker local vision model can't degrade
    it — unlike ``/reextract`` which re-reads the receipt. Handles the Swedish
    double-stated Kundklubb form (discount printed both as a line AND in the
    summary field). Leaves the draft untouched when no single sign-flip
    reconciles it to the printed total.
    """
    ingest = _ingest(request)
    result = await ingest.repair_draft_discounts(txn_id)

    if result.error:
        err = result.error
        if err == "not_found":
            raise HTTPException(status_code=404, detail=f"Draft not found: {txn_id}")
        if err == "not_a_draft":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Only drafts can be repaired (current status: "
                    f"{result.status}). Reopen it first."
                ),
            )
        if err in ("ledger_unavailable", "reader_unavailable"):
            raise HTTPException(
                status_code=503, detail=f"Finance service not fully wired: {err}",
            )
        if err == "ledger_replace_refused":
            raise HTTPException(
                status_code=409,
                detail=(
                    "Draft changed during repair (approved or removed) — "
                    "reload and retry."
                ),
            )
        if err == "empty_draft_id":
            raise HTTPException(status_code=400, detail="draft id is required")
        if err == "draft_markdown_missing":
            raise HTTPException(
                status_code=422,
                detail=(
                    "The draft's pending file is missing — re-drop the original "
                    "receipt to /finance/inbox to ingest it fresh."
                ),
            )
        if err == "no_reconciling_flip":
            raise HTTPException(
                status_code=422,
                detail=(
                    "Couldn't reconcile this draft by flipping one discount "
                    "line — the totals don't resolve to a single misread sign. "
                    "Edit the line items by hand."
                ),
            )
        if err == "discount_repair_disabled":
            raise HTTPException(
                status_code=409,
                detail="Discount-sign repair is disabled in this build.",
            )
        # unexpected:* or any other engine-side error
        raise HTTPException(status_code=500, detail=err)

    # Success — totals may now reconcile, so the row's effect on period
    # totals can change; invalidate the dashboard summary cache.
    invalidate_finance_summary_cache(request)
    return result.to_dict()


@router.patch("/transactions/{txn_id}/draft")
async def correct_draft_fields(
    request: Request, txn_id: str, body: DraftCorrectionRequest,
) -> dict:
    """Hand-correct a draft's CORE extracted fields IN PLACE.

    The catch-all for any extraction failure — wrong merchant / date /
    currency / total / line items — regardless of cause. Unlike
    ``/reextract`` this NEVER re-reads the receipt image, so a weak local
    vision model can't degrade the user's correction; unlike
    ``/repair-discounts`` it doesn't require the draft to already
    reconcile (the user supplies the truth). Re-resolves the merchant when
    ``merchant_raw`` changes, re-validates from scratch (so
    ``totals_mismatch`` clears when the numbers are fixed), and re-syncs
    BOTH the durable pending markdown and the ledger row. Draft-only.
    """
    ingest = _ingest(request)

    # Map the optional line-item edits → LineItem objects. New rows carry
    # no item_id (engine assigns one). Only forward category/project when
    # provided so omission keeps the existing slug.
    items: list[LineItem] | None = None
    if body.items is not None:
        items = [
            LineItem(
                item_id=(it.item_id or ""),
                description=it.description,
                quantity=it.quantity,
                unit_price=it.unit_price,
                amount=it.amount,
                item_code=it.item_code,
                tax_rate=it.tax_rate,
                category_slug=(it.category_slug or ""),
                project_slug=(it.project_slug or ""),
            )
            for it in body.items
        ]

    # Map the optional VAT-breakdown edits → TaxLine objects. An empty list
    # CLEARS a stale breakdown (the engine treats `is not None` as "replace").
    tax_breakdown: list[TaxLine] | None = None
    if body.tax_breakdown is not None:
        tax_breakdown = [
            TaxLine(rate=tl.rate, amount=tl.amount, taxable_base=tl.taxable_base)
            for tl in body.tax_breakdown
        ]

    result = await ingest.correct_draft(
        txn_id,
        merchant_raw=body.merchant_raw,
        txn_date=body.txn_date,
        currency=body.currency,
        total=body.total,
        tax=body.tax,
        subtotal=body.subtotal,
        discount_total=body.discount_total,
        discount_description=body.discount_description,
        payment_method=body.payment_method,
        vendor_tax_id=body.vendor_tax_id,
        vendor_address=body.vendor_address,
        receipt_number=body.receipt_number,
        items=items,
        tax_breakdown=tax_breakdown,
    )

    if result.error:
        err = result.error
        if err in ("not_found", "draft_not_found"):
            raise HTTPException(status_code=404, detail=f"Draft not found: {txn_id}")
        if err == "not_a_draft":
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Only drafts can be corrected (current status: "
                    f"{result.status}). Reopen it first."
                ),
            )
        if err == "ledger_replace_refused":
            raise HTTPException(
                status_code=409,
                detail=(
                    "Draft changed during correction (approved or removed) — "
                    "reload and retry."
                ),
            )
        if err == "empty_patch":
            raise HTTPException(status_code=400, detail="No fields to change.")
        if err == "empty_draft_id":
            raise HTTPException(status_code=400, detail="draft id is required")
        if err in ("ledger_unavailable", "reader_unavailable"):
            raise HTTPException(
                status_code=503, detail=f"Finance service not fully wired: {err}",
            )
        # unexpected:* or any other engine-side error
        raise HTTPException(status_code=500, detail=err)

    # Corrected totals/merchant can change the row's effect on period
    # totals; invalidate the dashboard summary cache.
    invalidate_finance_summary_cache(request)
    return result.to_dict()


# ────────────────────────────────────────────────────────────────────
# Self-learning extraction hints (2026-06-16) — the auto-propose-hint loop.
# The hint-learning analyzer (finance/hint_learning.py) writes merchant-hint
# proposals when the user keeps correcting a merchant the same way. These
# routes are the user-approval surface: approve writes the hint onto the
# merchant (the existing re-extract path then uses it); reject cooldowns the
# (merchant, pattern). Proposals also surface in the unified /proposals inbox.
# ────────────────────────────────────────────────────────────────────
def _append_extraction_hint(existing: str, new_hint: str) -> str:
    """Append a new hint line to a merchant's extraction_hints, deduped.

    Returns the existing hints unchanged if ``new_hint`` already appears
    (case-insensitive substring) so re-approving the same pattern is a no-op.
    Newline-separated — one hint per line.
    """
    existing = (existing or "").strip()
    new_hint = (new_hint or "").strip()
    if not new_hint:
        return existing
    if new_hint.lower() in existing.lower():
        return existing
    return f"{existing}\n{new_hint}".strip() if existing else new_hint


@router.get("/hint-proposals")
async def list_hint_proposals(request: Request) -> dict:
    """List pending auto-learned merchant extraction-hint proposals.

    Rule 20: ``total`` is the true count; ``has_more`` is False (bounded by
    domain — one proposal per (merchant, pattern), not paginated).
    """
    vp = _vault_paths(request)
    if vp is None:
        return {"items": [], "total": 0, "has_more": False}
    from agntspace.automation import capability_proposals as cap
    items = [p.to_dict() for p in cap.list_pending(vp.root_dir, "merchant-hint")]
    return {"items": items, "total": len(items), "has_more": False}


@router.post("/hint-proposals/{proposal_id}/approve")
async def approve_hint_proposal(request: Request, proposal_id: str) -> dict:
    """Approve a learned hint → write it onto the merchant's extraction_hints.

    The existing trouble-triggered re-extraction path reads
    ``merchant.extraction_hints`` and prepends it to the vision prompt, so the
    next receipt from this merchant extracts correctly the first time. The
    hint is APPENDED (never clobbers a user-authored hint). Idempotent — if the
    merchant already carries this hint, the write is a no-op.
    """
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.automation import capability_proposals as cap
    prop = cap.get_proposal(vp.root_dir, "merchant-hint", proposal_id)
    if prop is None:
        raise HTTPException(
            status_code=404, detail=f"Hint proposal not found: {proposal_id}",
        )
    slug = str(prop.payload.get("merchant_slug") or "").strip()
    hint_text = str(prop.payload.get("hint_text") or "").strip()
    if not slug or not hint_text:
        raise HTTPException(
            status_code=400,
            detail="Proposal payload missing merchant_slug or hint_text.",
        )
    merchants = _merchants(request)
    merchant = await merchants.get(slug)
    if merchant is None:
        # Merchant vanished between proposal + approve — discard the stale
        # pending so it stops surfacing.
        cap.reject_proposal(vp.root_dir, "merchant-hint", proposal_id)
        raise HTTPException(
            status_code=410,
            detail=f"Merchant '{slug}' no longer exists; proposal discarded.",
        )
    new_hints = _append_extraction_hint(merchant.extraction_hints, hint_text)
    await merchants.upsert_merchant(
        slug=slug,
        canonical_name=merchant.canonical_name,
        extraction_hints=new_hints,
    )
    cap.reject_proposal(vp.root_dir, "merchant-hint", proposal_id)
    return {
        "approved": True,
        "merchant_slug": slug,
        "extraction_hints": new_hints,
    }


@router.post("/hint-proposals/{proposal_id}/reject")
async def reject_hint_proposal(request: Request, proposal_id: str) -> dict:
    """Reject a learned hint → cooldown the (merchant, pattern) + discard.

    Records a cooldown so the analyzer doesn't re-propose the same pattern
    for ``cooldown_days`` even if the user keeps correcting it that way.
    """
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.automation import capability_proposals as cap
    from agntspace.finance import hint_learning as hl
    prop = cap.get_proposal(vp.root_dir, "merchant-hint", proposal_id)
    if prop is None:
        raise HTTPException(
            status_code=404, detail=f"Hint proposal not found: {proposal_id}",
        )
    slug = str(prop.payload.get("merchant_slug") or "").strip()
    signature = str(prop.payload.get("signature") or "").strip()
    cfg = hl.resolve_config(getattr(request.app.state, "skills", None))
    if slug and signature:
        cooldown_path = vp.resolve("system/finance-hint-learning/cooldowns.json")
        hl.record_rejection(
            cooldown_path, slug, signature, days=int(cfg.get("cooldown_days", 30)),
        )
    cap.reject_proposal(vp.root_dir, "merchant-hint", proposal_id)
    return {"rejected": True, "merchant_slug": slug}


# ────────────────────────────────────────────────────────────────────
# Receipt exemplars (2026-06-28) — the buyer-vs-seller few-shot loop.
# Sibling to hint-proposals: the exemplar-learning analyzer
# (finance/exemplar_store.py) proposes a receipt-exemplar when extraction
# keeps picking the wrong party (buyer instead of seller). Approve appends
# the lesson to the injectable approved store (the re-extraction path reads
# it); reject cooldowns the (key_slug, pattern). Surfaced in /proposals too.
# ────────────────────────────────────────────────────────────────────
@router.get("/exemplar-proposals")
async def list_exemplar_proposals(request: Request) -> dict:
    """List pending auto-learned buyer-vs-seller exemplar proposals.

    Rule 20: ``total`` is the true count; ``has_more`` is False (one proposal
    per (key_slug, pattern), not paginated).
    """
    vp = _vault_paths(request)
    if vp is None:
        return {"items": [], "total": 0, "has_more": False}
    from agntspace.automation import capability_proposals as cap
    items = [p.to_dict() for p in cap.list_pending(vp.root_dir, "receipt-exemplar")]
    return {"items": items, "total": len(items), "has_more": False}


@router.post("/exemplar-proposals/{proposal_id}/approve")
async def approve_exemplar_proposal(request: Request, proposal_id: str) -> dict:
    """Approve a learned exemplar → append it to the injectable approved store.

    The conditional re-extraction path reads approved exemplars for the misread
    merchant and injects the lesson, so the next time extraction picks that
    wrong party it re-reads to find the real seller. Idempotent — re-approving
    the same exemplar_id overwrites in place.
    """
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.automation import capability_proposals as cap
    from agntspace.finance import exemplar_store as ex
    prop = cap.get_proposal(vp.root_dir, "receipt-exemplar", proposal_id)
    if prop is None:
        raise HTTPException(
            status_code=404, detail=f"Exemplar proposal not found: {proposal_id}",
        )
    from datetime import UTC, datetime
    p = prop.payload
    exemplar_id = str(p.get("exemplar_id") or "").strip()
    key_slug = str(p.get("key_slug") or "").strip()
    lesson = str(p.get("lesson") or "").strip()
    if not exemplar_id or not key_slug or not lesson:
        raise HTTPException(
            status_code=400,
            detail="Proposal payload missing exemplar_id, key_slug, or lesson.",
        )
    now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    cfg = ex.resolve_config(getattr(request.app.state, "skills", None))
    exemplar = {
        "exemplar_id": exemplar_id,
        "key_slug": key_slug,
        "doc_type": str(p.get("doc_type") or "receipt"),
        "signature": str(p.get("signature") or ""),
        "wrong_name": str(p.get("wrong_name") or ""),
        "correct_examples": list(p.get("correct_examples") or []),
        "lesson": lesson,
        "evidence_count": int(p.get("evidence_count") or 0),
        "status": "approved",
        "source": "user_correction",
        "first_seen": str(p.get("first_seen") or now_iso),
        "last_seen": now_iso,
        "approved_at": now_iso,
    }
    approved_dir = vp.resolve("system/finance-exemplars/approved")
    ex.append_approved(
        approved_dir, exemplar, cap=int(cfg.get("max_exemplars_tracked", 50)),
    )
    cap.reject_proposal(vp.root_dir, "receipt-exemplar", proposal_id)
    return {"approved": True, "exemplar_id": exemplar_id, "key_slug": key_slug}


@router.post("/exemplar-proposals/{proposal_id}/reject")
async def reject_exemplar_proposal(request: Request, proposal_id: str) -> dict:
    """Reject a learned exemplar → cooldown the (key_slug, pattern) + discard."""
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.automation import capability_proposals as cap
    from agntspace.finance import exemplar_store as ex
    prop = cap.get_proposal(vp.root_dir, "receipt-exemplar", proposal_id)
    if prop is None:
        raise HTTPException(
            status_code=404, detail=f"Exemplar proposal not found: {proposal_id}",
        )
    key_slug = str(prop.payload.get("key_slug") or "").strip()
    signature = str(prop.payload.get("signature") or "").strip()
    cfg = ex.resolve_config(getattr(request.app.state, "skills", None))
    if key_slug and signature:
        cooldown_path = vp.resolve("system/finance-exemplars/cooldowns.json")
        ex.record_rejection(
            cooldown_path, key_slug, signature, days=int(cfg.get("cooldown_days", 30)),
        )
    cap.reject_proposal(vp.root_dir, "receipt-exemplar", proposal_id)
    return {"rejected": True, "key_slug": key_slug}


# ────────────────────────────────────────────────────────────────────
# Finance Learning dashboard (2026-06-28, Phase 2) — the legible "what
# have I taught it / is it improving" surface. Every number is sourced
# from real data (Rule 16): trust from the Bayesian "Financial reports"
# domain, counts from the hint-learning + exemplar stores. All list
# endpoints return {items, total, has_more} (Rule 20). Degrade to
# zeros / trust:null — NEVER 500 (a learning dashboard that errors on a
# fresh vault is worse than one that honestly shows "nothing yet").
# ────────────────────────────────────────────────────────────────────
_LEARNING_TRUST_DOMAIN = "Financial reports"  # arch:deterministic — trust-domain identifier (domains.yaml key, not strategy)


def _count_jsonl_lines(path) -> int:
    try:
        if not path.is_file():
            return 0
        return sum(1 for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip())
    except Exception:
        return 0


def _learning_dirs(vp):
    """Resolve the four learning store dirs. None-safe — returns a dict."""
    return {
        "hint_corrections": vp.resolve("system/finance-hint-learning/corrections"),
        "exemplar_evidence": vp.resolve("system/finance-exemplars/evidence"),
        "exemplar_approved": vp.resolve("system/finance-exemplars/approved"),
    }


def _aggregate_patterns(vp, *, limit: int) -> tuple[list[dict], int]:
    """Top correction patterns across hint-learning + exemplar evidence.

    Returns (items, true_total). Each item: kind / label / count / merchant.
    Pure filesystem aggregation — never raises (returns what it could read).
    """
    from agntspace.finance import exemplar_store as ex
    from agntspace.finance import hint_learning as hl

    dirs = _learning_dirs(vp)
    counts: dict[tuple, dict] = {}

    # Exemplar evidence — merchant-identity (buyer-vs-seller) patterns.
    edir = dirs["exemplar_evidence"]
    try:
        files = sorted(edir.glob("*.jsonl")) if edir.is_dir() else []
    except Exception:
        files = []
    for f in files:
        slug = f.stem
        for ev in ex.load_evidence(edir, slug):
            sig = str(ev.get("signature") or "")
            if not sig.startswith("merchant_identity:"):
                continue
            key = ("buyer_vs_seller", slug, sig)
            entry = counts.setdefault(key, {
                "kind": "buyer_vs_seller", "merchant_slug": slug,
                "label": f"Picked buyer '{ev.get('wrong_name', '')}' instead of the seller",
                "count": 0,
            })
            entry["count"] += 1

    # Hint corrections — item-removal + categorical field changes.
    hdir = dirs["hint_corrections"]
    try:
        hfiles = sorted(hdir.glob("*.jsonl")) if hdir.is_dir() else []
    except Exception:
        hfiles = []
    for f in hfiles:
        slug = f.stem
        for ev in hl.load_corrections(hdir, slug):
            for desc in ev.get("items_removed") or []:
                key = ("item_removal", slug, str(desc).lower())
                entry = counts.setdefault(key, {
                    "kind": "item_removal", "merchant_slug": slug,
                    "label": f"Removed line '{desc}'", "count": 0,
                })
                entry["count"] += 1
            fc = ev.get("field_changes") or {}
            if isinstance(fc, dict):
                for field, change in fc.items():
                    if not isinstance(change, dict):
                        continue
                    old, new = change.get("from", ""), change.get("to", "")
                    key = ("field_change", slug, f"{field}:{old}:{new}")
                    entry = counts.setdefault(key, {
                        "kind": "field_change", "merchant_slug": slug,
                        "label": f"{field}: {old} → {new}", "count": 0,
                    })
                    entry["count"] += 1

    ordered = sorted(counts.values(), key=lambda e: e["count"], reverse=True)
    total = len(ordered)
    return ordered[:limit], total


@router.get("/learning/summary")
async def learning_summary(request: Request) -> dict:
    """Header tiles for the Finance Learning dashboard.

    Every value from real data (Rule 16). Degrades to zeros / trust:null on a
    fresh vault — never 500.
    """
    vp = _vault_paths(request)
    out: dict = {
        "trust": None,
        "corrections_total": 0,
        "exemplars_approved_total": 0,
        "proposals_pending_total": 0,
        "merchants_with_learning_total": 0,
    }
    if vp is None:
        return out

    # Trust — the real Bayesian accuracy signal for receipt extraction.
    trust = getattr(request.app.state, "trust_service", None)
    if trust is not None:
        try:
            ex_trust = trust.explain_domain(_LEARNING_TRUST_DOMAIN)
            out["trust"] = {
                "domain": ex_trust.get("domain"),
                "score": ex_trust.get("score"),
                "effective_score": ex_trust.get("effective_score"),
                "evidence": ex_trust.get("evidence"),
                "level": ex_trust.get("level"),
                "alpha": ex_trust.get("alpha"),
                "beta": ex_trust.get("beta"),
                "path_to_next": ex_trust.get("path_to_next"),
            }
        except Exception:
            out["trust"] = None

    from agntspace.automation import capability_proposals as cap
    from agntspace.finance import exemplar_store as ex

    dirs = _learning_dirs(vp)
    learning_slugs: set[str] = set()

    # Corrections total = hint corrections + exemplar evidence events.
    corr = 0
    for key in ("hint_corrections", "exemplar_evidence"):
        d = dirs[key]
        try:
            for f in (d.glob("*.jsonl") if d.is_dir() else []):
                corr += _count_jsonl_lines(f)
                learning_slugs.add(f.stem)
        except Exception:
            pass
    out["corrections_total"] = corr

    # Approved exemplars.
    try:
        approved = ex.list_all_approved(dirs["exemplar_approved"])
        out["exemplars_approved_total"] = len(approved)
        for e in approved:
            learning_slugs.add(str(e.get("key_slug") or ""))
    except Exception:
        pass

    # Merchants carrying a user-authored / approved extraction_hints entry.
    try:
        merchants = _merchants(request)
        for m in await merchants.list_merchants(limit=10000):
            if (getattr(m, "extraction_hints", "") or "").strip():
                learning_slugs.add(m.merchant_slug)
    except Exception:
        pass
    learning_slugs.discard("")
    out["merchants_with_learning_total"] = len(learning_slugs)

    # Pending proposals across both learning kinds.
    try:
        out["proposals_pending_total"] = (
            len(cap.list_pending(vp.root_dir, "merchant-hint"))
            + len(cap.list_pending(vp.root_dir, "receipt-exemplar"))
        )
    except Exception:
        pass

    return out


@router.get("/learning/patterns")
async def learning_patterns(request: Request, limit: int = 20) -> dict:
    """Top correction patterns (Rule 20 shape). ``total`` is the true distinct
    pattern count, not ``len(items)``."""
    vp = _vault_paths(request)
    if vp is None:
        return {"items": [], "total": 0, "has_more": False}
    limit = max(1, min(int(limit), 200))
    items, total = _aggregate_patterns(vp, limit=limit)
    return {"items": items, "total": total, "has_more": total > len(items)}


@router.get("/learning/merchants")
async def learning_merchants(request: Request, limit: int = 50, offset: int = 0) -> dict:
    """Per-merchant learning state (Rule 20). The population is merchants WITH
    learning (hints / approved exemplars / correction evidence) — not all
    merchants — so the dashboard shows what was taught, not 500 empty rows."""
    vp = _vault_paths(request)
    if vp is None:
        return {"items": [], "total": 0, "has_more": False}
    limit = max(1, min(int(limit), 200))
    offset = max(0, int(offset))

    from agntspace.finance import exemplar_store as ex

    dirs = _learning_dirs(vp)
    state: dict[str, dict] = {}

    def _slot(slug: str) -> dict:
        return state.setdefault(slug, {
            "merchant_slug": slug, "canonical_name": slug,
            "has_hints": False, "hint_preview": "",
            "approved_exemplars": 0, "corrections": 0, "last_correction": "",
        })

    # Hint corrections + exemplar evidence → correction counts + recency.
    for key in ("hint_corrections", "exemplar_evidence"):
        d = dirs[key]
        try:
            files = sorted(d.glob("*.jsonl")) if d.is_dir() else []
        except Exception:
            files = []
        for f in files:
            slug = f.stem
            n = _count_jsonl_lines(f)
            if not n:
                continue
            slot = _slot(slug)
            slot["corrections"] += n
            try:
                last = [ln for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
                if last:
                    import json as _json
                    when = str(_json.loads(last[-1]).get("when") or "")
                    if when > slot["last_correction"]:
                        slot["last_correction"] = when
            except Exception:
                pass

    # Approved exemplars per (misread) slug.
    try:
        for e in ex.list_all_approved(dirs["exemplar_approved"]):
            slug = str(e.get("key_slug") or "")
            if slug:
                _slot(slug)["approved_exemplars"] += 1
    except Exception:
        pass

    # Resolve canonical names + extraction_hints from the merchant store.
    try:
        merchants = _merchants(request)
        for m in await merchants.list_merchants(limit=10000):
            hints = (getattr(m, "extraction_hints", "") or "").strip()
            if hints:
                slot = _slot(m.merchant_slug)
                slot["has_hints"] = True
                slot["hint_preview"] = hints[:160]
            if m.merchant_slug in state:
                state[m.merchant_slug]["canonical_name"] = m.canonical_name or m.merchant_slug
    except Exception:
        pass

    ordered = sorted(
        state.values(),
        key=lambda s: (s["corrections"] + s["approved_exemplars"], s["last_correction"]),
        reverse=True,
    )
    total = len(ordered)
    page = ordered[offset : offset + limit]
    return {"items": page, "total": total, "has_more": offset + len(page) < total}


@router.get("/learning/exemplars")
async def learning_exemplars(
    request: Request, merchant_slug: str = "", limit: int = 50, offset: int = 0,
) -> dict:
    """Approved injectable exemplars (Rule 20). Filter by ``merchant_slug`` (the
    misread key) or list all."""
    vp = _vault_paths(request)
    if vp is None:
        return {"items": [], "total": 0, "has_more": False}
    limit = max(1, min(int(limit), 200))
    offset = max(0, int(offset))
    from agntspace.finance import exemplar_store as ex
    approved_dir = vp.resolve("system/finance-exemplars/approved")
    slug = (merchant_slug or "").strip()
    items = ex.load_approved(approved_dir, slug) if slug else ex.list_all_approved(approved_dir)
    items = sorted(items, key=lambda e: str(e.get("last_seen", "")), reverse=True)
    total = len(items)
    page = items[offset : offset + limit]
    return {"items": page, "total": total, "has_more": offset + len(page) < total}


@router.delete("/learning/exemplars/{exemplar_id}")
async def prune_exemplar(request: Request, exemplar_id: str) -> dict:
    """Prune (remove) one approved exemplar so it stops being injected.

    Reversible: the user can re-teach it. Looks up the owning key_slug from
    the approved store so the caller only needs the exemplar_id.
    """
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.finance import exemplar_store as ex
    approved_dir = vp.resolve("system/finance-exemplars/approved")
    match = next(
        (e for e in ex.list_all_approved(approved_dir) if e.get("exemplar_id") == exemplar_id),
        None,
    )
    if match is None:
        raise HTTPException(status_code=404, detail=f"Exemplar not found: {exemplar_id}")
    key_slug = str(match.get("key_slug") or "")
    pruned = ex.prune_approved(approved_dir, key_slug, exemplar_id)
    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="finance", action="receipt_exemplar_pruned",
                summary=f"Pruned learned exemplar for '{key_slug}'",
                details={"exemplar_id": exemplar_id, "key_slug": key_slug},
                importance="low",
            )
        except Exception:
            pass
    return {"pruned": pruned, "exemplar_id": exemplar_id, "key_slug": key_slug}


async def _mirror_archived_transaction(request: Request, txn_id: str) -> None:
    """After a soft-delete, move the markdown mirror to ``archived/``.

    SQL-primary materialized-export rule: a ``transactions/`` file still
    claiming ``verified`` for an archived row lies to every file-based
    reader. Never blocks the archive — the row is canonical regardless.
    """
    try:
        row = await _ledger(request).get_transaction(txn_id)
        if row is None or row.status != TransactionStatus.ARCHIVED:
            return
        archive_transaction_markdown(_writer(request), _vault_paths(request), row)
    except Exception:
        log.exception("archive: mirror move failed for %s", txn_id)


@router.delete("/transactions/{txn_id}")
async def delete_transaction(request: Request, txn_id: str) -> dict:
    """Soft-delete (archive). Reversible by re-approving."""
    ok = await _ledger(request).soft_delete_transaction(txn_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    # The on-disk mirror follows the row (chip task_974bb83a, 2026-09-01).
    await _mirror_archived_transaction(request, txn_id)
    # Archive removes from period totals; invalidate dashboard cache.
    invalidate_finance_summary_cache(request)
    return {"ok": True, "txn_id": txn_id, "status": "archived"}


# ────────────────────────────────────────────────────────────────────
# Reopen — flip verified back to draft (Phase 2)
# ────────────────────────────────────────────────────────────────────
@router.post("/transactions/{txn_id}/reopen")
async def reopen_transaction(request: Request, txn_id: str) -> dict:
    """Flip a verified or archived transaction back to ``draft``.

    Use case: user spots a wrong category or project on a transaction
    they already approved. Reopen returns it to the editable draft pool;
    the user edits items, then re-approves. Budget consumption is
    automatically released on reopen so re-approval re-consumes against
    current budgets — never double-counted.

    Refuses to reopen rejected rows; those go through approve directly
    (the approve route already accepts ``draft`` and ``rejected``).
    """
    ledger = _ledger(request)
    txn = await ledger.get_transaction(txn_id)
    if txn is None:
        raise HTTPException(status_code=404, detail=f"Transaction not found: {txn_id}")
    if txn.status == TransactionStatus.REJECTED:
        raise HTTPException(
            status_code=409,
            detail="Rejected transactions cannot be reopened — use approve directly.",
        )
    if txn.status == TransactionStatus.DRAFT:
        # Already a draft; idempotent return.
        return {"ok": True, "txn_id": txn_id, "status": "draft", "noop": True}
    ok = await ledger.reopen_transaction(txn_id)
    if not ok:
        raise HTTPException(status_code=500, detail="Reopen failed.")
    # The old status's mirror must not outlive the reopen (chip
    # task_974bb83a): a transactions/ file claiming `verified` — or an
    # archived/ file — for a row that is now a draft is mirror drift.
    # `txn` is the pre-reopen fetch, so its status says which file exists.
    try:
        paths = _vault_paths(request)
        if paths is not None:
            if txn.status == TransactionStatus.ARCHIVED:
                remove_archived_markdown(paths, txn_id)
            else:
                remove_transaction_markdown(paths, txn_id=txn_id, txn_date=txn.txn_date)
    except Exception:
        log.exception("reopen: stale mirror removal failed for %s", txn_id)
    # Re-materialise the pending/ working copy (2026-08-14): approve removes
    # it when the draft settles, so reopen — the inverse — re-creates it,
    # keeping the invariant "status=draft ⟺ a pending/ file exists". The
    # edit paths would reconstruct from the row anyway (correct_draft's
    # fallback); this just keeps the folder honest. Never blocks the reopen.
    try:
        writer = _writer(request)
        row = await ledger.get_transaction(txn_id)
        if writer is not None and row is not None:
            write_draft(writer, draft_from_transaction(row))
    except Exception:
        log.exception("reopen: pending/ re-materialise failed for %s", txn_id)
    # Verified→draft removes the txn from period totals AND releases
    # consumed budget — both visible on the dashboard.
    invalidate_finance_summary_cache(request)
    return {"ok": True, "txn_id": txn_id, "status": "draft"}


# ────────────────────────────────────────────────────────────────────
# Budgets (Phase 2)
# ────────────────────────────────────────────────────────────────────
@router.post("/budgets")
async def create_budget(request: Request, body: BudgetUpsertRequest) -> dict:
    """Create or update a budget for a (period, scope, category) tuple.

    Idempotent on the scope tuple — re-posting with the same period +
    scope_type + scope_slug + category_slug updates the amount in place
    rather than creating a duplicate. The user thinks of "the groceries
    budget for May", not "budget #42".
    """
    ledger = _ledger(request)
    budget = Budget(
        budget_id="",
        period=body.period,
        scope_type=body.scope_type,
        scope_slug=body.scope_slug,
        category_slug=body.category_slug,
        amount=body.amount,
        currency=body.currency,
        notes=body.notes,
    )
    bid = await ledger.upsert_budget(budget)
    if not bid:
        raise HTTPException(status_code=500, detail="Budget upsert failed.")
    # Budget count + traffic-light status surface on the dashboard.
    invalidate_finance_summary_cache(request)
    return {"ok": True, "budget_id": bid}


@router.get("/budgets")
async def list_budgets(
    request: Request,
    period: str = "",
    scope_type: str = "",
    scope_slug: str = "",
    category_slug: str = "",
) -> dict:
    """List budgets with their consumption snapshots.

    Each entry includes ``spent`` (decimal string), ``txn_count``, and
    ``percent_consumed`` (float in [0.0, ∞) — values >1.0 mean over budget).
    Currency is the budget's own currency; consumption is summed only
    over txns that matched the budget's currency exactly.
    """
    ledger = _ledger(request)
    budgets = await ledger.list_budgets(
        period=period,
        scope_type=scope_type,
        scope_slug=scope_slug,
        category_slug=category_slug,
    )
    out: list[dict] = []
    for budget in budgets:
        consumption = await ledger.get_budget_consumption(budget.budget_id)
        try:
            from decimal import Decimal
            cap = Decimal(budget.amount or "0.00")
            spent = Decimal(consumption.get("spent", "0.00") or "0.00")
            pct = float(spent / cap) if cap > 0 else 0.0
        except Exception:
            pct = 0.0
        out.append({
            "budget_id": budget.budget_id,
            "period": budget.period,
            "scope_type": budget.scope_type,
            "scope_slug": budget.scope_slug,
            "category_slug": budget.category_slug,
            "amount": budget.amount,
            "currency": budget.currency,
            "notes": budget.notes,
            "created_at": budget.created_at,
            "updated_at": budget.updated_at,
            "spent": consumption.get("spent", "0.00"),
            "txn_count": consumption.get("txn_count", 0),
            "percent_consumed": pct,
        })
    return {"items": out, "total": len(out)}


@router.get("/budgets/{budget_id}")
async def get_budget(request: Request, budget_id: str) -> dict:
    """Single budget with consumption + contributing txn ids."""
    ledger = _ledger(request)
    budget = await ledger.get_budget(budget_id)
    if budget is None:
        raise HTTPException(status_code=404, detail=f"Budget not found: {budget_id}")
    consumption = await ledger.get_budget_consumption(budget_id)
    return {
        "budget_id": budget.budget_id,
        "period": budget.period,
        "scope_type": budget.scope_type,
        "scope_slug": budget.scope_slug,
        "category_slug": budget.category_slug,
        "amount": budget.amount,
        "currency": budget.currency,
        "notes": budget.notes,
        "created_at": budget.created_at,
        "updated_at": budget.updated_at,
        "spent": consumption.get("spent", "0.00"),
        "txn_count": consumption.get("txn_count", 0),
        "txn_ids": consumption.get("txn_ids", []),
    }


@router.put("/budgets/{budget_id}")
async def update_budget(
    request: Request, budget_id: str, body: BudgetUpsertRequest,
) -> dict:
    """Update an existing budget's amount, currency, or notes.

    Scope fields (period / scope_type / scope_slug / category_slug) are
    immutable on a given budget row — to "change scope" delete this
    budget and create a new one. Same UX pattern as renaming a project:
    rename = delete + create.
    """
    ledger = _ledger(request)
    existing = await ledger.get_budget(budget_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Budget not found: {budget_id}")
    # Refuse scope changes — defensive (frontend shouldn't send them)
    if (
        body.period != existing.period
        or body.scope_type != existing.scope_type
        or body.scope_slug != existing.scope_slug
        or body.category_slug != existing.category_slug
    ):
        raise HTTPException(
            status_code=409,
            detail="Cannot change a budget's scope — delete and recreate.",
        )
    updated = Budget(
        budget_id=existing.budget_id,
        period=existing.period,
        scope_type=existing.scope_type,
        scope_slug=existing.scope_slug,
        category_slug=existing.category_slug,
        amount=body.amount,
        currency=body.currency,
        notes=body.notes,
        created_at=existing.created_at,
    )
    bid = await ledger.upsert_budget(updated)
    invalidate_finance_summary_cache(request)
    return {"ok": True, "budget_id": bid}


@router.delete("/budgets/{budget_id}")
async def delete_budget(request: Request, budget_id: str) -> dict:
    """Hard-delete a budget. Cleans up consumption rows."""
    ledger = _ledger(request)
    ok = await ledger.delete_budget(budget_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Budget not found: {budget_id}")
    invalidate_finance_summary_cache(request)
    return {"ok": True, "budget_id": budget_id}


@router.post("/budgets/{budget_id}/reconsume")
async def reconsume_budget(request: Request, budget_id: str) -> dict:
    """Recompute consumption for a budget by replaying every verified txn.

    Useful when a budget was added AFTER transactions were already approved.
    Walks every verified transaction and applies ``consume_budget`` for it
    so the budget catches up. Idempotent on the (budget_id, txn_id) primary
    key in ``finance_budget_consumed``.
    """
    ledger = _ledger(request)
    budget = await ledger.get_budget(budget_id)
    if budget is None:
        raise HTTPException(status_code=404, detail=f"Budget not found: {budget_id}")
    # Walk verified txns in the budget's period (or "monthly"/"yearly" rolling
    # windows — let consume_budget's matcher handle the period decision).
    txns = await ledger.list_transactions(status="verified", limit=10000)
    consumed_total = 0
    for txn in txns:
        result = await ledger.consume_budget(txn.txn_id)
        if any(c["budget_id"] == budget_id for c in result.get("consumed", [])):
            consumed_total += 1
    consumption = await ledger.get_budget_consumption(budget_id)
    return {
        "ok": True,
        "budget_id": budget_id,
        "scanned": len(txns),
        "applied": consumed_total,
        "spent": consumption.get("spent", "0.00"),
        "txn_count": consumption.get("txn_count", 0),
    }


# ────────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────────
def _attachment_url(txn) -> str:
    """Build a canonical URL for the transaction's attached receipt.

    Returns ``""`` when the transaction has no usable attachment (manual
    entry, deleted source, unsupported file type). The UI uses presence of
    this URL to decide whether to render a thumbnail.
    """
    source = (getattr(txn, "source_file", "") or "").replace("\\", "/").strip()
    if not source:
        return ""
    if not (
        source.startswith("finance/inbox/")
        or source.startswith("finance/library/")
    ):
        return ""
    ext = Path(source).suffix.lower()
    if ext not in _PHOTO_EXTS:
        return ""
    txn_id = getattr(txn, "txn_id", "")
    if not txn_id:
        return ""
    return f"/api/finance/transactions/{txn_id}/attachment"


def _attachment_kind(txn) -> str:
    """Classify the attachment for the UI: ``image`` | ``pdf`` | ``""``."""
    source = (getattr(txn, "source_file", "") or "").lower()
    if not source:
        return ""
    ext = Path(source).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    if ext in {".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif"}:
        return "image"
    return ""


def _payment_status_value(txn) -> str:
    """The wire form of ``payment_status`` — "" means NOT ASSERTED.

    Tolerates a plain string (in-memory ledger rows) as well as the enum, so
    one representation reaching the API can't blank the field for the UI.
    """
    raw = getattr(txn, "payment_status", "")
    return raw.value if isinstance(raw, PaymentStatus) else str(raw or "")


def _row_is_settled(txn, settled_after_hours: float | None) -> bool:
    """Has the classifier had its chance at this row?

    The age floor is the SAME knob the uncategorized-line detector reads
    (``min_age_hours``), threaded in rather than re-derived, so the badge the
    user sees and the proposal they receive can never disagree about which side
    of the line a row sits on. Unknown/unparseable timestamps read as settled
    for the same reason the sweep does: a row we cannot date is far more likely
    old than minutes-old.
    """
    if settled_after_hours is None:
        return True
    raw = str(getattr(txn, "created_at", "") or "")
    if not raw:
        return True
    try:
        from datetime import UTC, datetime, timedelta

        created = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        return created <= datetime.now(UTC) - timedelta(hours=settled_after_hours)
    except ValueError:
        return True


def _category_ctx(request: Request) -> tuple[list[str] | None, float | None]:
    """(skip_phrases, settled_after_hours) for the category-state badge.

    Returns ``(None, None)`` when the skill config is unreadable — the
    serializer then OMITS ``category_state`` rather than emitting a guess.
    Falling back to "pending" would tell the user the classifier is still
    working on rows it finished with months ago (Rule 16).
    """
    try:
        skills = getattr(request.app.state, "skills", None)
        if skills is None:
            return None, None
        cfg = skills.load_skill_config_file(
            "transaction-categorize", "categories.yaml",
        )
        phrases = (
            [str(x).lower() for x in (cfg.get("dont_autoclassify") or []) if x]
            if isinstance(cfg, dict) else []
        )
        detect = skills.load_skill_config_file(
            "uncategorized-line-detect", "detect.yaml",
        )
        hours = 24.0
        if isinstance(detect, dict):
            try:
                hours = float(detect.get("min_age_hours", hours))
            except (TypeError, ValueError):
                pass
        return phrases, hours
    except Exception:
        log.debug("category-state context unavailable", exc_info=True)
        return None, None


async def _overlay_extraction_models(request: Request, rows: list[dict]) -> None:
    """Name the model that read a receipt when the row itself does not.

    Reads the activity event recorded at ingest. Does not write the ledger.
    """
    from agntspace.finance.extraction_model import overlay_recorded_models

    await overlay_recorded_models(rows, _activity(request))


def _transaction_to_dict(
    txn, *, include_items: bool = False,
    skip_phrases: list[str] | None = None,
    settled_after_hours: float | None = None,
) -> dict:
    from datetime import UTC, datetime

    out = {
        "txn_id": txn.txn_id,
        "txn_date": txn.txn_date,
        "merchant_slug": txn.merchant_slug,
        "currency": txn.currency,
        "total": txn.total,
        "tax": txn.tax,
        "project_slug": txn.project_slug,
        # Phase 2 — suggestion provenance: WHO last set the project_slug.
        # "merchant_history" / "llm" / "user" / "user_override" / "" .
        "project_source": getattr(txn, "project_source", "") or "",
        # Merchant provenance — the axis the merchant slug never had, so a
        # matched guess and a value out of the user's own records rendered
        # identically. See finance/types.py MERCHANT_SOURCES.
        "merchant_source": getattr(txn, "merchant_source", "") or "",
        # Capital vs operating (SPEND_KINDS). Empty = not asserted.
        "spend_kind": getattr(txn, "spend_kind", "") or "",
        "status": txn.status.value,
        "payment_method": txn.payment_method,
        "source_file": txn.source_file,
        "attachment_url": _attachment_url(txn),
        "attachment_kind": _attachment_kind(txn),
        "correlation_id": txn.correlation_id,
        "created_at": txn.created_at,
        "verified_at": txn.verified_at,
        "item_count": len(txn.items),
        # Phase 2 — audit flags now persisted on the ledger row, not just
        # the markdown. Empty list when ingest had nothing to flag.
        "audit_flags": list(getattr(txn, "audit_flags", ()) or ()),
        # Phase 1.5 accounting fields (stored since 2026-04-25, exposed now)
        "receipt_number": getattr(txn, "receipt_number", "") or "",
        "document_type": getattr(txn, "document_type", "") or "",
        "subtotal": getattr(txn, "subtotal", "") or "",
        "vendor_tax_id": getattr(txn, "vendor_tax_id", "") or "",
        "vendor_address": getattr(txn, "vendor_address", "") or "",
        "due_date": getattr(txn, "due_date", "") or "",
        "discount_total": getattr(txn, "discount_total", "") or "",
        "discount_description": getattr(txn, "discount_description", "") or "",
        "tip": getattr(txn, "tip", "") or "",
        "buyer_tax_id": getattr(txn, "buyer_tax_id", "") or "",
        "reverse_charge": bool(getattr(txn, "reverse_charge", False)),
        # ── Phase 2.2 — settlement state ──
        "payment_status": _payment_status_value(txn),
        "payment_status_source": getattr(txn, "payment_status_source", "") or "",
        "paid_date": getattr(txn, "paid_date", "") or "",
        "paid_amount": getattr(txn, "paid_amount", "") or "",
        "reconciled": bool(getattr(txn, "reconciled", False)),
        "reconciled_date": getattr(txn, "reconciled_date", "") or "",
        "reimbursable": bool(getattr(txn, "reimbursable", False)),
        "reimbursed": bool(getattr(txn, "reimbursed", False)),
        "tags": list(getattr(txn, "tags", ()) or ()),
        # Money-flow direction (2026-08-04): expense | income | transfer |
        # loan_payment. Drives which aggregates a row appears in.
        "txn_type": getattr(txn, "txn_type", "expense") or "expense",
        # The model that read this receipt. Empty when that call was not
        # recorded. A blank is not filled with the model configured now.
        "extraction_model": getattr(txn, "extraction_model", "") or "",
        # DERIVED, never stored — both would be wrong the day after they were
        # written. Computed here so the UI, the CLI and the agent all read one
        # answer instead of each doing its own date arithmetic (Rule 20).
        "outstanding_amount": (
            txn.outstanding_amount() if hasattr(txn, "outstanding_amount") else ""
        ),
        "overdue": (
            txn.is_overdue(today=datetime.now(UTC).strftime("%Y-%m-%d"))
            if hasattr(txn, "is_overdue") else False
        ),
    }
    if include_items:
        # Discount→item linking (derived, deterministic): which product line a
        # separate discount row reduces, and the net actually paid per item
        # after its linked discounts. Lets the UI show "net per item" + group a
        # discount under the item it applies to, without a stored/stale field.
        from agntspace.finance.discounts import link_discounts, net_amounts
        from agntspace.finance.suggestions import category_state as _category_state
        from agntspace.finance.suggestions import (
            project_attribution_state as _project_attribution_state,
        )

        _settled = _row_is_settled(txn, settled_after_hours)
        # Why the receipt-level project reads the way it does — drafts only
        # (that's where the user is deciding; a verified row's header is a
        # closed question). Same shared classifier the engine writes headers
        # with, so the card's explanation and the engine's behaviour cannot
        # disagree. Omitted when no explanation is owed.
        if txn.status == TransactionStatus.DRAFT:
            _pa = _project_attribution_state(txn, settled=_settled)
            if _pa is not None:
                out["project_attribution"] = _pa
        _disc_links = link_discounts(txn.items)
        _nets = net_amounts(txn.items)
        # Net / VAT / gross per printed row (derived, never stored). Present
        # only for rows whose rate AND the document's convention (rows
        # VAT-inclusive vs pre-tax) are proven from its own numbers — the same
        # helpers the annotation engine uses to remove a row's VAT. An
        # unprovable row has no entry, and the UI shows a dash, not a guess.
        from decimal import Decimal as _Decimal

        from agntspace.finance.ingest import _currency_tolerance
        from agntspace.finance.vat import split_line_vat

        _vat_split = split_line_vat(
            txn,
            tolerance=_Decimal(str(_currency_tolerance(getattr(txn, "currency", "") or ""))),
        )
        out["items"] = [
            {
                "item_id": item.item_id,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "amount": item.amount,
                "category_slug": item.category_slug,
                "project_slug": item.project_slug,
                "tax_deductible": item.tax_deductible,
                "notes": item.notes,
                # Phase 2 — per-line suggestion provenance
                "category_source": getattr(item, "category_source", "") or "",
                "project_source": getattr(item, "project_source", "") or "",
                # Phase 1.5 — line-level fields
                "item_code": getattr(item, "item_code", "") or "",
                "discount": getattr(item, "discount", "") or "",
                "tax_rate": getattr(item, "tax_rate", "") or "",
                # Discount linking (derived) — empty target = not a linked discount.
                "discount_target_id": _disc_links.get(item.item_id, ""),
                "net_amount": _nets.get(item.item_id, item.amount),
                # `net_amount` above is "after linked discounts"; this is the
                # VAT split of the row as printed. Absent = not provable.
                **(
                    {"vat_split": _vat_split[item.item_id]}
                    if item.item_id in _vat_split else {}
                ),
                # Which of the four things this cell means (2026-08-06). A
                # blank category_slug carried three meanings — not yet
                # classified, deliberately skipped, and could-not-be-placed —
                # and rendered as one empty dropdown, which reads as a
                # DECISION. Rule 26: a pending state must not look like an
                # answer, and an unplaceable one must be visible (it becomes a
                # Rule 21 proposal). Omitted entirely when the caller cannot
                # supply the context, because a guessed state is worse than
                # none: the UI falls back to the old plain blank.
                **(
                    {"category_state": _category_state(
                        item, skip_phrases, settled=_settled,
                    )}
                    if skip_phrases is not None else {}
                ),
            }
            for item in txn.items
        ]
    return out


# ────────────────────────────────────────────────────────────────────
# Reports — list / get / generate / delete period reports
# ────────────────────────────────────────────────────────────────────

# Finance activity events the UI surfaces. Anomaly + budget-alert events
# come from the heartbeat-driven services; receipt + approval events come
# from the activity middleware on user-initiated routes.
_FINANCE_ACTIVITY_ACTIONS = frozenset({  # arch:deterministic — activity-action identifiers emitted by finance routes; structural to the audit log shape, not strategy
    "transaction_anomaly_flagged",
    "budget_threshold_crossed",
    "receipt_ingested",
    "receipt_ledger_persist_failed",
    "receipt_reextracted",
    "receipt_reextract_failed",
    "receipt_discounts_repaired",
    "receipt_discount_repair_no_match",
    "receipt_draft_corrected",
    "receipt_unsupported_parked",
    "transaction_approved",
    "transaction_rejected",
    "transaction_updated",
    "transaction_deleted",
    "transaction_uploaded",
    "transaction_reopened",
    "budget_created",
    "budget_updated",
    "budget_deleted",
    "merchant_upserted",
    "merchant_auto_created",
    "draft_reconciled",
    "reconcile_pass_completed",
    "finance_reconciled",
    "merchant_hint_proposed",
    "merchant_hint_approved",
    "merchant_hint_rejected",
    "receipt_exemplar_proposed",
    "receipt_exemplar_approved",
    "receipt_exemplar_rejected",
    "receipt_exemplar_pruned",
    "category_created",
    "category_updated",
    "category_renamed",
    "category_deleted",
    "category_skiplist_updated",
    "category_orphan_proposed",
    "category_orphan_adopted",
})


def _vault_paths(request: Request):
    return getattr(request.app.state, "vault_paths", None)


def _activity(request: Request):
    return getattr(request.app.state, "activity_logger", None)


def _parse_report_filename(filename: str) -> str:
    """Defang an inbound filename so it cannot escape ``finance/reports/``.

    Returns just the basename, stripped of any path traversal.
    Refuses anything that doesn't end in ``.md``.
    """
    # Strip any path separators — only basenames allowed
    base = Path(filename).name
    if not base or base.startswith("."):
        raise HTTPException(status_code=400, detail="Invalid report filename.")
    if not base.endswith(".md"):
        raise HTTPException(status_code=400, detail="Reports are markdown files (.md).")
    return base


def _read_report_frontmatter(report_path: Path) -> tuple[dict, str]:
    """Split frontmatter + body from a report file. Forgiving of malformed input."""
    try:
        content = report_path.read_text(encoding="utf-8")
    except OSError:
        return {}, ""

    if not content.startswith("---\n"):
        return {}, content

    end = content.find("\n---\n", 4)
    if end == -1:
        return {}, content

    fm_text = content[4:end]
    body = content[end + 5:]

    fm: dict[str, str] = {}
    for line in fm_text.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        # Strip matched surrounding quotes
        if (val.startswith('"') and val.endswith('"') and len(val) >= 2) or (
            val.startswith("'") and val.endswith("'") and len(val) >= 2
        ):
            val = val[1:-1]
        fm[key] = val
    return fm, body


@router.get("/reports")
async def list_finance_reports(request: Request, limit: int = 100) -> dict:
    """List generated period reports under ``agntspace-finance/reports/``.

    Returns newest-first with frontmatter parsed (period, scope, generated_at,
    title) plus raw filename + logical path for downstream fetches.
    """
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")

    reports_dir = paths.resolve("finance/reports")
    if not reports_dir.is_dir():
        return {"items": [], "total": 0, "has_more": False}

    items: list[dict] = []
    for md_path in reports_dir.glob("*.md"):
        if md_path.name.startswith("."):
            continue
        fm, _body = _read_report_frontmatter(md_path)
        try:
            mtime = md_path.stat().st_mtime
        except OSError:
            mtime = 0.0
        items.append({
            "filename": md_path.name,
            "path": f"finance/reports/{md_path.name}",
            "title": fm.get("title", md_path.stem),
            "period": fm.get("period", ""),
            "scope": fm.get("scope", "all"),
            "generated_at": fm.get("generated_at", ""),
            "date": fm.get("date", ""),
            "mtime": mtime,
        })

    # Newest-first: prefer generated_at when present, fall back to mtime
    items.sort(
        key=lambda it: (it["generated_at"] or "", it["mtime"]),
        reverse=True,
    )
    total = len(items)
    capped_limit = max(1, min(limit, 500))
    return {
        "items": items[:capped_limit],
        "total": total,
        "has_more": total > capped_limit,
    }


@router.get("/reports/{filename}")
async def get_finance_report(request: Request, filename: str) -> dict:
    """Read a single report file's frontmatter + markdown body."""
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")

    base = _parse_report_filename(filename)
    report_path = paths.resolve(f"finance/reports/{base}")
    if not report_path.is_file():
        raise HTTPException(status_code=404, detail=f"Report not found: {base}")

    fm, body = _read_report_frontmatter(report_path)
    try:
        mtime = report_path.stat().st_mtime
    except OSError:
        mtime = 0.0
    return {
        "filename": base,
        "path": f"finance/reports/{base}",
        "title": fm.get("title", report_path.stem),
        "period": fm.get("period", ""),
        "scope": fm.get("scope", "all"),
        "generated_at": fm.get("generated_at", ""),
        "date": fm.get("date", ""),
        "frontmatter": fm,
        "content": body,
        "mtime": mtime,
    }


@router.post("/reports")
async def generate_finance_report_route(
    request: Request, body: GenerateReportRequest,
) -> dict:
    """Generate a period report and write to ``finance/reports/``.

    Delegates to the same ``generate_period_report`` engine the agent tool
    uses, so the UI and the agent see identical output.
    """
    from agntspace.finance.reports import generate_period_report

    ledger = _ledger(request)
    writer = _writer(request)
    result = await generate_period_report(
        ledger,
        writer,
        period=body.period,
        scope=body.scope,
    )
    if "error" in result:
        # Surface the engine's error as a 500 — the user explicitly asked
        # for the report and there's no graceful degrade.
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.delete("/reports/{filename}")
async def delete_finance_report(request: Request, filename: str) -> dict:
    """Delete a generated report file."""
    paths = _vault_paths(request)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")

    base = _parse_report_filename(filename)
    report_path = paths.resolve(f"finance/reports/{base}")
    if not report_path.is_file():
        raise HTTPException(status_code=404, detail=f"Report not found: {base}")

    try:
        report_path.unlink()
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Delete failed: {exc}") from exc

    return {"ok": True, "filename": base, "path": f"finance/reports/{base}"}


# ────────────────────────────────────────────────────────────────────
# Activity feed — finance-specific events for sidebar panel + dashboard
# ────────────────────────────────────────────────────────────────────
@router.get("/activity")
async def finance_activity(
    request: Request,
    since: str | None = None,
    min_importance: str = "low",
    limit: int = 50,
) -> dict:
    """Return recent finance activity events.

    Filters today's ActivityLogger buffer to finance-specific actions
    (anomaly flags, budget alerts, receipt ingest, approvals, etc.).
    Today-only by design — buffer resets at local midnight, matching
    the dashboard background-work toaster's contract.

    Returns newest-first.
    """
    activity = _activity(request)
    from datetime import UTC, datetime

    from agntspace.infra.timezone import format_iso_local

    now = format_iso_local(datetime.now(UTC))
    if activity is None:
        return {"items": [], "total": 0, "now": now, "has_more": False}

    capped = max(1, min(limit, 200))
    try:
        events = activity.get_recent_events(
            since_iso=since,
            categories=["user"],
            min_importance=min_importance,
            # Pull a bigger window so the action filter has material to draw from
            limit=capped * 4,
        )
    except Exception:
        log.exception("finance activity query failed")
        return {"items": [], "total": 0, "now": now, "has_more": False}

    # Filter to finance-specific actions
    matching = [e for e in events if e.action in _FINANCE_ACTIVITY_ACTIONS]
    # Newest-first
    matching.reverse()

    serialized = [
        {
            "category": e.category,
            "action": e.action,
            "summary": e.summary,
            "details": e.details,
            "timestamp": e.timestamp,
            "importance": e.importance,
            "correlation_id": e.correlation_id,
        }
        for e in matching[:capped]
    ]
    return {
        "items": serialized,
        "total": len(matching),
        "now": now,
        "has_more": len(matching) > capped,
    }


# ────────────────────────────────────────────────────────────────────
# Dashboard summary — single aggregate endpoint for the dashboard card
# ────────────────────────────────────────────────────────────────────
# ── Dashboard-poll perf cache (shipped 2026-05-11 night-3) ────────────
# /api/finance/summary is polled every ~15s from the Finance dashboard
# card. Each call fetches up to 10k verified transactions, walks every
# line item to aggregate by category/merchant/currency, AND queries
# budget consumption per budget. Heavy. Pattern mirrors goals/progress-
# summary and research/recent: TTL cache keyed by period + single-flight
# lock to coalesce burst polls.
_FINANCE_SUMMARY_CACHE: dict[tuple, dict] = {}
_FINANCE_SUMMARY_TTL = 15.0
_FINANCE_SUMMARY_LOCK = asyncio.Lock()

# /api/finance/analytics shares the summary cache's lifecycle: same TTL,
# same single-flight shape, and the SAME invalidation entry point — a
# mutation that stales the summary stales the year-over-year view too.
_FINANCE_ANALYTICS_CACHE: dict[tuple, dict] = {}
_FINANCE_ANALYTICS_LOCK = asyncio.Lock()

# The other dashboard views (aggregations, recurring, insights, follow-ups)
# and the duplicate audit: one cache keyed by the ledger revision plus the
# user's calendar day (several views answer relative to today). A view is
# rebuilt only when the ledger changed, the day turned, or the TTL ceiling
# passed (which bounds what a non-ledger input, such as the project list,
# can leave stale). Same invalidation entry point as the summary.
_FINANCE_VIEW_CACHE: dict[tuple, dict] = {}
_FINANCE_VIEW_LOCKS: dict[tuple, asyncio.Lock] = {}
_FINANCE_VIEW_TTL = 60.0


async def _revision_cached(request: Request, key: tuple, build: Any) -> Any:
    """Return ``await build()``, reused while the ledger revision and the
    local day are unchanged. Concurrent callers for one key build once. A
    ledger without a revision (in-memory) always builds."""
    from agntspace.infra.timezone import local_today

    ledger = _ledger(request)
    revision_fn = getattr(ledger, "cache_revision", None)
    revision = await revision_fn() if revision_fn is not None else None
    if revision is None:
        return await build()
    full_key = (app_cache_key(request.app), *key)

    def _fresh(stamp: tuple) -> Any:
        hit = _FINANCE_VIEW_CACHE.get(full_key)
        if hit and hit["stamp"] == stamp and _time_finance.monotonic() - hit["ts"] < _FINANCE_VIEW_TTL:
            return hit
        return None

    hit = _fresh((revision, local_today()))
    if hit is not None:
        return hit["data"]
    # A lock per event loop: tests run several loops in one process.
    lock = _FINANCE_VIEW_LOCKS.setdefault((id(asyncio.get_running_loop()), full_key), asyncio.Lock())
    async with lock:
        stamp = (await revision_fn(), local_today())
        hit = _fresh(stamp)
        if hit is not None:
            return hit["data"]
        data = await build()
        _FINANCE_VIEW_CACHE[full_key] = {"ts": _time_finance.monotonic(), "stamp": stamp, "data": data}
        return data


def invalidate_finance_summary_cache(request: Request) -> None:
    """Drop EVERY period entry for this app from the summary cache so
    the next dashboard poll reflects the mutation.

    The cache key is ``(app_cache_key(app), period)`` — different from the goals
    cache's plain ``app_cache_key(app)`` shape — because the dashboard sometimes
    asks for "this month" and the period selector asks for "all" /
    "2026-05" / "2026-Q1". A mutation affects ALL periods (a verified
    transaction lands in some month + the all-time view), so
    invalidation must walk the cache and pop every entry whose first
    tuple element matches.

    Without this, the user approves a draft transaction → next poll on
    the dashboard's Finance card still shows the pre-approval state for
    up to 15 seconds.

    Also drops the /analytics cache — every mutation that changes the
    summary changes the year view, and two caches with one invalidation
    path is the only arrangement that cannot drift.
    """
    app_id = app_cache_key(request.app)
    for key in [k for k in _FINANCE_SUMMARY_CACHE if k[0] == app_id]:
        _FINANCE_SUMMARY_CACHE.pop(key, None)
    for key in [k for k in _FINANCE_ANALYTICS_CACHE if k[0] == app_id]:
        _FINANCE_ANALYTICS_CACHE.pop(key, None)
    for key in [k for k in _FINANCE_VIEW_CACHE if k[0] == app_id]:
        _FINANCE_VIEW_CACHE.pop(key, None)


@router.get("/summary")
async def finance_summary(request: Request, period: str = "") -> dict:
    """Aggregate finance state for the dashboard card.

    Returns spend in the requested period (defaults to current month) as
    multi-currency totals, top categories, top merchants, draft + budget
    counts, and today's anomaly + budget-alert counts. One round-trip,
    cheap, suitable for 15s polling.

    Perf: cached for 15s per ``period``. Single-flight lock coalesces
    burst polls (4-5 concurrent dashboard polls produce ONE ledger walk).
    """
    # Default period: "all" — show full history at a glance. Was current
    # month, which left vaults with sparse spend looking empty.
    period = (period or "").strip().lower() or "all"

    cache_key = (app_cache_key(request.app), period)
    ledger = _ledger(request)
    revision = await ledger.cache_revision()
    now = _time_finance.monotonic()
    cached = _FINANCE_SUMMARY_CACHE.get(cache_key)
    if cached and revision is not None and cached.get("revision") == revision and (now - cached["ts"]) < _FINANCE_SUMMARY_TTL and cached.get("data") is not None:
        return cached["data"]

    async with _FINANCE_SUMMARY_LOCK:
        revision = await ledger.cache_revision()
        cached = _FINANCE_SUMMARY_CACHE.get(cache_key)
        if cached and revision is not None and cached.get("revision") == revision and (_time_finance.monotonic() - cached["ts"]) < _FINANCE_SUMMARY_TTL and cached.get("data") is not None:
            return cached["data"]
        data = await _build_finance_summary(request, period)
        _FINANCE_SUMMARY_CACHE[cache_key] = {"ts": _time_finance.monotonic(), "data": data, "revision": revision}
        return data


async def _build_finance_summary(request: Request, period: str) -> dict:
    """Pure compute for finance_summary — extracted so the route body is
    just the cache wrapper.

    The spend/category/merchant aggregation + all-time coverage now come from
    the shared ``finance.summary.build_spend_summary`` helper so the dashboard
    card, the ``finance_summary`` agent tool, and the chat prompt's ``# Finances``
    block all quote the SAME numbers (Rule 20). The request-scoped bits below
    (drafts, merchants, budgets, today's anomalies/alerts) stay here because
    they need ``app.state`` services, not just the ledger.
    """
    from decimal import Decimal

    from agntspace.finance.summary import build_spend_summary

    ledger = _ledger(request)

    core = await build_spend_summary(ledger, period=period, top_n=5)

    # Drafts + merchants + budgets — true counts, never the length of a capped
    # page (Rule 20): both used to be len() of a 200-row list, so a ledger with
    # 308 merchants read as exactly 200.
    drafts_count = await ledger.count_transactions(status="draft")

    merchants_svc = getattr(request.app.state, "merchant_resolver", None)
    merchants_count = 0
    if merchants_svc is not None:
        try:
            merchants_count = await merchants_svc.count_merchants()
        except Exception:
            pass

    # Budgets with consumption — band classification feeds the traffic-light.
    # Bands come from budget-track/config/thresholds.yaml via the SAME
    # classifier the alert engine uses (classify_budget_band). This route
    # used to hardcode 0.75/0.95/1.0 against the YAML's 0.80/1.00/1.20 —
    # the dashboard and the alerts disagreed about "near cap" (Rule 12/20).
    from agntspace.finance.budget_alerts import classify_budget_band

    thresholds: dict = {}
    loader = getattr(request.app.state, "skills", None)
    if loader is not None:
        try:
            band_cfg = loader.load_skill_config_file("budget-track", "thresholds.yaml")
            if isinstance(band_cfg, dict) and isinstance(band_cfg.get("thresholds"), dict):
                thresholds = band_cfg["thresholds"]
        except Exception:
            log.debug("budget-track thresholds unreadable", exc_info=True)

    budgets = await ledger.list_budgets()
    budget_status = {"on_track": 0, "near_cap": 0, "at_cap": 0, "over_cap": 0}
    for budget in budgets:
        try:
            consumption = await ledger.get_budget_consumption(budget.budget_id)
            cap = Decimal(budget.amount or "0.00")
            spent = Decimal(consumption.get("spent", "0.00") or "0.00")
            pct = float(spent / cap) if cap > 0 else 0.0
        except Exception:
            pct = 0.0
        band, _band_cfg = classify_budget_band(pct, thresholds)
        if band in budget_status:
            budget_status[band] += 1
        else:
            # No thresholds YAML (or a renamed band): count it somewhere
            # visible rather than dropping it — an uncounted budget is a
            # silent lie in the traffic-light (Rule 20).
            budget_status[band] = budget_status.get(band, 0) + 1

    # Today's anomaly + budget-alert counts (in-memory buffer)
    activity = _activity(request)
    anomalies_today = 0
    alerts_today = 0
    latest_anomaly: dict | None = None
    latest_alert: dict | None = None
    filtered = getattr(ledger, "privacy_filtered", False) is True
    if activity is not None and not filtered:
        try:
            events = activity.get_recent_events(
                categories=["user"], min_importance="low", limit=200,
            )
            for e in events:
                if e.action == "transaction_anomaly_flagged":
                    anomalies_today += 1
                    latest_anomaly = {
                        "summary": e.summary,
                        "timestamp": e.timestamp,
                        "importance": e.importance,
                        "details": e.details,
                    }
                elif e.action == "budget_threshold_crossed":
                    alerts_today += 1
                    latest_alert = {
                        "summary": e.summary,
                        "timestamp": e.timestamp,
                        "importance": e.importance,
                        "details": e.details,
                    }
        except Exception:
            log.exception("summary activity query failed")

    # Quarantined receipts — the passive, LLM-independent "needs attention"
    # count (2026-07-05: closes the silent-quarantine gap where receipts died
    # on a provider rate-limit with no durable user-facing signal). Cheap dir
    # scan, no LLM, no channel — always available even when everything else is
    # down. Drives the dashboard badge + /finance banner.
    quarantine_count = 0
    vp = _vault_paths(request)
    if vp is not None and not filtered:
        try:
            from agntspace.finance.quarantine import count_quarantined
            quarantine_count = count_quarantined(vp)
        except Exception:
            log.debug("quarantine count failed", exc_info=True)

    return {
        # period, spend, txn_count, top_categories, top_merchants, coverage
        **core,
        "privacy_filtered": filtered,
        "drafts_count": drafts_count,
        "merchants_count": merchants_count,
        "budgets_total": len(budgets),
        "budget_status": budget_status,
        "anomalies_today": anomalies_today,
        "alerts_today": alerts_today,
        "latest_anomaly": latest_anomaly,
        "latest_alert": latest_alert,
        "quarantine_count": quarantine_count,
    }


# ────────────────────────────────────────────────────────────────────
# Quarantined receipts — the passive, LLM-independent "needs attention"
# surface (2026-07-05). The finance inbox watcher parks receipts it can't
# extract into finance/inbox/quarantine/; these routes list / restore
# (retry) / delete them so a failed receipt never dies silently again.
# See finance/quarantine.py for the full rationale.
# ────────────────────────────────────────────────────────────────────
@router.get("/quarantine")
async def list_quarantine(request: Request) -> dict:
    """List parked receipts that need attention (Rule 20 shape).

    ``total`` is the true count. No pagination: the quarantine folder is
    inherently small (only failed receipts land here).
    """
    vp = _vault_paths(request)
    if vp is None:
        return {"items": [], "total": 0, "has_more": False}
    from agntspace.finance.quarantine import list_quarantined
    items = list_quarantined(vp)

    # Rule 26 — explain each parked receipt. The signal is `failure_kind` (a
    # closed enum); `reason` carries the underlying provider error for the
    # `*_call_failed` kinds, which is what lets those fall through to the
    # specific LLM rules instead of a finance-generic one.
    from agntspace.automation.remediation import annotate_remediation

    annotate_remediation(
        items,
        getattr(request.app.state, "remediation_catalog", None),
        signal_keys=("failure_kind",),
        error_keys=("reason", "failure_kind"),
    )

    # The model's own advice for THIS receipt outranks any rule, which can only
    # speak about the kind. Prepended rather than replacing so the user still
    # gets the generic options (retry, delete) alongside the specific one.
    for item in items:
        advice = str(item.get("suggested_action") or "").strip()
        if advice and isinstance(item.get("remedies"), list):
            item["remedies"] = [
                {"kind": "manual", "label": advice, "detail": "Suggested for this receipt."},
                *item["remedies"],
            ]

    return {"items": items, "total": len(items), "has_more": False}


@router.post("/quarantine/{filename}/restore")
async def restore_quarantine(request: Request, filename: str) -> dict:
    """Move a parked receipt back to finance/inbox/ so the watcher retries it.

    User-initiated (a click in the /finance quarantine banner) — emits a
    Rule-13 activity event so the agent sees the manual restore. The watcher
    cleared the file's fail counter on quarantine, so it retries from 0.
    """
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.finance.quarantine import QuarantineError, restore_quarantined
    try:
        result = restore_quarantined(vp, filename)
    except QuarantineError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="receipt_restored_from_quarantine",
                summary=f"Restored quarantined receipt {result['filename']} for re-ingest",
                details={"filename": result["filename"], "via": "ui"},
                importance="medium",
            )
        except Exception:
            log.debug("activity log failed for quarantine restore", exc_info=True)
    invalidate_finance_summary_cache(request)
    return {"ok": True, **result}


@router.delete("/quarantine/{filename}")
async def delete_quarantine(request: Request, filename: str) -> dict:
    """Permanently delete a parked receipt + its sidecar (destructive)."""
    vp = _vault_paths(request)
    if vp is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired.")
    from agntspace.finance.quarantine import QuarantineError, delete_quarantined
    try:
        result = delete_quarantined(vp, filename)
    except QuarantineError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    activity = _activity(request)
    if activity is not None:
        try:
            activity.log(
                category="user",
                action="receipt_quarantine_deleted",
                summary=f"Deleted quarantined receipt {result['filename']}",
                details={"filename": result["filename"], "via": "ui"},
                importance="medium",
            )
        except Exception:
            log.debug("activity log failed for quarantine delete", exc_info=True)
    invalidate_finance_summary_cache(request)
    return {"ok": True, **result}


class BackfillVatRequest(BaseModel):
    commit: bool = False
    limit: int | None = None
    model: str = ""
    txn_ids: list[str] | None = None


@router.post("/backfill-vat")
async def backfill_vat(request: Request, body: BackfillVatRequest) -> dict:
    """Re-read receipts still on disk and NON-DESTRUCTIVELY fill missing
    VAT/MOMS on existing transactions.

    Dry-run by default (``commit=false``) — returns the proposed per-receipt
    fills WITHOUT writing anything. ``commit=true`` applies them: fills only
    empty VAT fields (tax / subtotal / tax_breakdown / vendor_tax_id /
    reverse_charge), only when the re-read total matches the stored record,
    and NEVER touches verified totals / merchants / items. Runs in the server
    process because it holds the live ledger. Driven by the /finance "Backfill
    VAT" button + the ``agntspace finance-backfill-vat`` CLI.
    """
    ingest = _ingest(request)
    result = await ingest.backfill_vat_batch(
        commit=body.commit, limit=body.limit, model=(body.model or None),
        txn_ids=body.txn_ids,
    )
    invalidate_finance_summary_cache(request)
    return result


# ────────────────────────────────────────────────────────────────────
# Aggregations — by-project, by-category, monthly time-series
# ────────────────────────────────────────────────────────────────────


@router.post("/fx-total")
async def finance_fx_total(request: Request, body: FxTotalRequest) -> dict:
    """Convert a multi-currency total with dated, sourced FX evidence.

    The endpoint deliberately returns ``total=None`` when any leg is missing:
    a partial converted total must never look like a complete project total.
    When the requested day is unavailable from a latest-only provider (for
    example an ECB weekend), retry without a date and label that leg as a
    current-rate fallback.  The total remains useful without pretending that
    the substituted rate belongs to the requested day.
    Network access is performed by the configured market-data service and this
    POST route is contract-gated as ``fetch_market_data``.
    """
    from datetime import date
    from decimal import Decimal

    from agntspace.infra.money import MoneyError, fmt, mul, parse, precision_for
    from agntspace.infra.timezone import now_local

    target = (body.target_currency or "").strip().upper()
    if len(target) != 3 or not target.isalpha():
        raise HTTPException(status_code=422, detail="target_currency must be a 3-letter ISO code")
    if not body.amounts:
        raise HTTPException(status_code=422, detail="at least one amount is required")
    day = (body.as_of or now_local().date().isoformat()).strip()
    try:
        date.fromisoformat(day)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="as_of must be ISO YYYY-MM-DD") from exc

    market = getattr(request.app.state, "market_data", None)
    if market is None:
        raise HTTPException(status_code=503, detail="Market-data service is not configured.")

    converted: list[dict] = []
    gaps: list[dict] = []
    current_rate_currencies: list[str] = []
    current_rate_total = Decimal("0")
    total = Decimal("0")
    precision = precision_for(target)
    for row in body.amounts:
        source = (row.currency or "").strip().upper()
        if len(source) != 3 or not source.isalpha():
            gaps.append({"currency": source or "—", "reason": "not an ISO currency code"})
            continue
        try:
            amount = parse(row.amount)
        except MoneyError as exc:
            raise HTTPException(status_code=422, detail=f"invalid {source} amount: {exc}") from exc

        quote = await market.fx_rate(source, target, on=day)
        used_current_rate = False
        error = str(quote.get("error") or "")
        if (not quote.get("ok") or not quote.get("rate")) and error.startswith(
            "date_unavailable:"
        ):
            quote = await market.fx_rate(source, target, on="")
            used_current_rate = bool(quote.get("ok") and quote.get("rate"))
            if used_current_rate:
                current_rate_currencies.append(source)
        if not quote.get("ok") or not quote.get("rate"):
            gaps.append({
                "currency": source,
                "reason": str(quote.get("error") or "no usable rate"),
            })
            continue
        try:
            value = mul(amount, str(quote["rate"]), precision=precision)
        except MoneyError as exc:
            gaps.append({"currency": source, "reason": str(exc)})
            continue
        total += parse(value)
        if used_current_rate:
            current_rate_total += parse(value)
        provenance = quote.get("provenance") or {}
        converted.append({
            "source_currency": source,
            "source_amount": fmt(amount, precision=precision_for(source)),
            "target_currency": target,
            "converted_amount": value,
            "rate": str(quote["rate"]),
            "rate_date": str(quote.get("as_of") or provenance.get("as_of") or day),
            "provider": str(provenance.get("provider") or "identity"),
            "description": str(provenance.get("describe") or ""),
            "used_current_rate": used_current_rate,
        })

    complete = not gaps and len(converted) == len(body.amounts)
    return {
        "target_currency": target,
        "as_of": day,
        "complete": complete,
        "total": fmt(total, precision=precision) if complete else None,
        "used_current_rates": bool(current_rate_currencies),
        "current_rate_currencies": current_rate_currencies,
        "current_rate_total": fmt(current_rate_total, precision=precision),
        "current_rate_share": (
            str((current_rate_total / total).quantize(Decimal("0.0001")))
            if complete and total
            else "0"
        ),
        "converted": converted,
        "gaps": gaps,
    }


def _shift_month(period_ym: str, delta: int) -> str:
    """Add ``delta`` calendar months to a ``YYYY-MM`` period. Returns ``YYYY-MM``."""
    try:
        year = int(period_ym[0:4])
        month = int(period_ym[5:7])
    except (ValueError, IndexError):
        return period_ym
    total = year * 12 + (month - 1) + delta
    new_year, new_month0 = divmod(total, 12)
    return f"{new_year:04d}-{new_month0 + 1:02d}"


def _txn_falls_in_month(txn_date: str, ym: str) -> bool:
    """True when ``YYYY-MM-DD`` starts with ``YYYY-MM-``."""
    return bool(txn_date) and txn_date.startswith(ym + "-")


def _decimal_pct(numerator: Decimal, denominator: Decimal) -> float:  # type: ignore[name-defined]
    """Safe percent = num/denom as float. 0 when denom == 0."""
    from decimal import Decimal
    if denominator == Decimal("0"):
        return 0.0
    try:
        return float(numerator / denominator)
    except Exception:
        return 0.0


@router.get("/aggregations")
async def finance_aggregations(
    request: Request,
    period: str = "",
    months_back: int = 12,
) -> dict:
    """Per-project + per-category + monthly spend rollup, reused per ledger
    revision (see ``_build_finance_aggregations`` for the shape)."""
    key = (
        "aggregations",
        (period or "").strip().lower() or "all",
        max(1, min(months_back, 24)),
    )
    return await _revision_cached(
        request, key, lambda: _build_finance_aggregations(request, period, months_back),
    )


async def _build_finance_aggregations(
    request: Request,
    period: str = "",
    months_back: int = 12,
) -> dict:
    """Per-project + per-category + 12-month spend rollup for the dashboard.

    Returns three orthogonal slices:
      - ``by_project``: one row per project_slug present in verified txns
        for the period. Includes prior-period total + MoM delta + linked
        budget consumption (when a budget targets this project). Every row
        carries ``title`` and ``parent``. A project with sub-projects that
        spent in the period also carries ``rollup`` (its own spend plus its
        sub-projects', same fields) and ``sub_projects``; it is listed even
        with no spend of its own. ``spend`` is always the project's own.
      - ``by_category``: one row per category_slug seen in line items for
        the period. Same shape as by_project for cross-comparison.
      - ``by_month``: ``months_back`` months of multi-currency spend totals
        + txn counts. Newest-last so the UI can render left-to-right
        without reversing.

    All amounts are decimal strings (no FX conversion — Phase 2.2 layer 2).
    Multi-currency rollup keeps each currency separate to avoid silent
    summing.
    """
    from decimal import Decimal

    from agntspace.infra.timezone import now_local

    period = (period or "").strip().lower()
    # Local: the only use is the by_month anchor, a calendar month over txn_date.
    today = now_local()
    # Default period is "all" — show the user their full history. Was
    # current-month, which left vaults with sparse spend looking empty.
    if not period:
        period = "all"
    # Prior period only makes sense for explicit calendar months (YYYY-MM).
    # For "all" / "yearly" / quarterly / annual periods, MoM delta has no
    # meaningful predecessor — frontend hides the delta UI when prior == "".
    prior = _shift_month(period, -1) if len(period) == 7 and period[4] == "-" else ""

    ledger = _ledger(request)
    # Same cap as build_spend_summary — the two walks must see the same
    # rows or the dashboard's sections disagree past the smaller cap
    # (Rule 20; a personal ledger never approaches this bound).
    # Spend rows only: these are CONSUMPTION breakdowns (money-flow axis) —
    # income, transfers and loan payments live in the flows/cash-flow views.
    from agntspace.finance.ledger import load_verified
    from agntspace.finance.types import is_spend_type as _is_spend

    all_verified = [
        t for t in await load_verified(ledger)
        if _is_spend(getattr(t, "txn_type", None))
    ]

    from agntspace.finance.ledger import _period_includes_date

    period_txns = [t for t in all_verified if _period_includes_date(period, t.txn_date)]
    prior_txns = (
        [t for t in all_verified if _period_includes_date(prior, t.txn_date)]
        if prior
        else []
    )

    # ── by_project ─────────────────────────────────────────────────
    # Effective-project semantics (split-receipt aware):
    #   1. Per line item: item.project_slug (set explicitly on the line)
    #      OR txn.project_slug (the receipt's overall project) OR "(no project)".
    #   2. Each line item's amount goes to its effective project's bucket.
    #   3. Each distinct effective project on a txn gets txn_count += 1.
    # Why this matters: users often categorize at the LINE-ITEM level (every
    # item on a Bauhaus receipt → "development-of-agntspace") and leave the
    # txn-level project_slug empty. The old code only looked at txn-level →
    # all that work was invisible in the rollup. Fixed by walking items and
    # using item project as primary, txn project as fallback.
    # Shared with finance/analytics.py — ONE effective-project rule, so this
    # breakdown and the year-over-year analytics can never disagree about
    # which project a line item belongs to.
    from agntspace.finance.analytics import UNATTRIBUTED_PROJECT as UNATTRIBUTED_SLUG
    from agntspace.finance.analytics import effective_project as _effective_project

    def _ensure_proj_bucket(d: dict, slug: str) -> dict:
        return d.setdefault(slug, {
            "spend": {},  # currency → Decimal
            "txn_count": 0,
            "categories": {},
            "merchants": {},
        })

    # Sub-projects (one level, from the project service). Each line keeps the
    # project it was assigned to; the same walk keyed by ``tree.root`` gives a
    # parent its total including its sub-projects, with txn_count counting a
    # receipt split across two sub-projects once.
    from agntspace.finance.project_tree import load_project_tree

    tree = await load_project_tree(getattr(request.app.state, "project_service", None))

    def _bucket_spend(txns, key) -> dict[str, dict]:
        buckets: dict[str, dict] = {}
        for t in txns:
            cur = (t.currency or "").upper() or "—"
            items = list(t.items or ())
            if not items:
                # Headless txn — attribute the whole total to the txn's project
                slug = key(t.project_slug or UNATTRIBUTED_SLUG)
                bucket = _ensure_proj_bucket(buckets, slug)
                try:
                    total = Decimal(t.total or "0.00")
                except Exception:
                    total = Decimal("0.00")
                bucket["spend"][cur] = bucket["spend"].get(cur, Decimal("0")) + total
                bucket["txn_count"] += 1
                if t.merchant_slug:
                    bucket["merchants"][t.merchant_slug] = bucket["merchants"].get(t.merchant_slug, Decimal("0")) + total
                continue

            seen_proj_for_txn: set[str] = set()
            for item in items:
                slug = key(_effective_project(item, t))
                bucket = _ensure_proj_bucket(buckets, slug)
                try:
                    amt = Decimal(item.amount or "0.00")
                except Exception:
                    amt = Decimal("0.00")
                bucket["spend"][cur] = bucket["spend"].get(cur, Decimal("0")) + amt
                if t.merchant_slug:
                    bucket["merchants"][t.merchant_slug] = bucket["merchants"].get(t.merchant_slug, Decimal("0")) + amt
                cat = item.category_slug or ""
                if cat:
                    bucket["categories"][cat] = bucket["categories"].get(cat, Decimal("0")) + amt
                seen_proj_for_txn.add(slug)
            # txn_count += 1 for each distinct effective project this txn touched
            for slug in seen_proj_for_txn:
                buckets[slug]["txn_count"] += 1
        return buckets

    def _prior_spend(txns, key) -> dict[str, Decimal]:
        totals: dict[str, Decimal] = {}
        for t in txns:
            items = list(t.items or ())
            if not items:
                slug = key(t.project_slug or UNATTRIBUTED_SLUG)
                try:
                    total = Decimal(t.total or "0.00")
                except Exception:
                    total = Decimal("0.00")
                totals[slug] = totals.get(slug, Decimal("0")) + total
                continue
            for item in items:
                slug = key(_effective_project(item, t))
                try:
                    amt = Decimal(item.amount or "0.00")
                except Exception:
                    amt = Decimal("0.00")
                totals[slug] = totals.get(slug, Decimal("0")) + amt
        return totals

    def _own(slug: str) -> str:
        return slug

    proj_now = _bucket_spend(period_txns, _own)
    proj_prior = _prior_spend(prior_txns, _own)

    # Pull budgets to mark which projects have one + show consumption.
    # Each snapshot now carries a `remaining` field (cap - spent, decimal
    # string, may be negative when over budget) so the UI doesn't have to
    # recompute it client-side.
    budgets = await ledger.list_budgets()
    proj_budgets: dict[str, list[dict]] = {}
    for b in budgets:
        if b.scope_type == "project" and b.scope_slug:
            consumption = await ledger.get_budget_consumption(b.budget_id)
            try:
                cap = Decimal(b.amount or "0.00")
                spent = Decimal(consumption.get("spent", "0.00") or "0.00")
                remaining = cap - spent
                pct = float(spent / cap) if cap > 0 else 0.0
            except Exception:
                pct = 0.0
                remaining = Decimal("0.00")
            proj_budgets.setdefault(b.scope_slug, []).append({
                "budget_id": b.budget_id,
                "period": b.period,
                "amount": b.amount,
                "currency": b.currency,
                "spent": consumption.get("spent", "0.00"),
                "remaining": f"{remaining:.2f}",
                "percent_consumed": pct,
            })

    def _spend_row(bucket: dict, prior_total: Decimal) -> dict:
        # Pick "primary currency" as the largest one for delta math
        primary_total = max(bucket["spend"].values()) if bucket["spend"] else Decimal("0")
        primary_cur = ""
        for cur, amt in bucket["spend"].items():
            if amt == primary_total:
                primary_cur = cur
                break
        delta_pct = 0.0
        if prior_total > 0:
            delta_pct = float((primary_total - prior_total) / prior_total)
        elif primary_total > 0:
            delta_pct = 1.0  # 100% increase from zero
        top_cat = max(bucket["categories"].items(), key=lambda kv: kv[1], default=("", Decimal("0")))
        top_merch = max(bucket["merchants"].items(), key=lambda kv: kv[1], default=("", Decimal("0")))
        return {
            "spend": [
                {"currency": cur, "total": f"{amt:.2f}"}
                for cur, amt in sorted(bucket["spend"].items())
            ],
            "primary_currency": primary_cur,
            "primary_total": f"{primary_total:.2f}",
            "txn_count": bucket["txn_count"],
            "prior_total": f"{prior_total:.2f}",
            "mom_delta_pct": delta_pct,
            "top_category": top_cat[0] or "",
            "top_merchant": top_merch[0] or "",
        }

    by_project: list[dict] = []
    rows_by_slug: dict[str, dict] = {}
    for slug, bucket in proj_now.items():
        row = {
            "slug": slug,
            **_spend_row(bucket, proj_prior.get(slug, Decimal("0"))),
            "budgets": proj_budgets.get(slug, []),
        }
        by_project.append(row)
        rows_by_slug[slug] = row

    # A parent's row carries ``rollup``: its own spend plus its sub-projects',
    # in the same shape. ``spend``/``primary_total`` stay the project's OWN
    # figures, so summing rows never counts a line twice. A parent with no
    # lines of its own but spending sub-projects still gets a row (own spend
    # empty) — otherwise the parent would be missing from the list.
    if tree.children_of:
        rolled_now = _bucket_spend(period_txns, tree.root)
        rolled_prior = _prior_spend(prior_txns, tree.root)
        for parent, children in tree.children_of.items():
            rolled = rolled_now.get(parent)
            if rolled is None:
                continue
            row = rows_by_slug.get(parent)
            if row is None:
                row = {
                    "slug": parent,
                    **_spend_row(_ensure_proj_bucket({}, parent), Decimal("0")),
                    "budgets": proj_budgets.get(parent, []),
                }
                by_project.append(row)
                rows_by_slug[parent] = row
            row["rollup"] = _spend_row(rolled, rolled_prior.get(parent, Decimal("0")))
            row["sub_projects"] = list(children)
    for row in by_project:
        row["title"] = tree.title(row["slug"])
        row["parent"] = tree.parent_of.get(row["slug"], "")
    by_project.sort(
        key=lambda p: Decimal((p.get("rollup") or p)["primary_total"] or "0"),
        reverse=True,
    )

    # ── by_category ────────────────────────────────────────────────
    cat_now: dict[str, dict] = {}
    for t in period_txns:
        cur = (t.currency or "").upper() or "—"
        for item in (t.items or ()):
            cat = item.category_slug or "(uncategorized)"
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                amt = Decimal("0.00")
            bucket = cat_now.setdefault(cat, {
                "spend": {},
                "txn_count": 0,
                "txns": set(),
                "merchants": {},
                "projects": {},
            })
            bucket["spend"][cur] = bucket["spend"].get(cur, Decimal("0")) + amt
            bucket["txns"].add(t.txn_id)
            if t.merchant_slug:
                bucket["merchants"][t.merchant_slug] = bucket["merchants"].get(t.merchant_slug, Decimal("0")) + amt
            project_for_item = (item.project_slug or t.project_slug or "")
            if project_for_item:
                bucket["projects"][project_for_item] = bucket["projects"].get(project_for_item, Decimal("0")) + amt

    cat_prior: dict[str, Decimal] = {}
    for t in prior_txns:
        for item in (t.items or ()):
            cat = item.category_slug or "(uncategorized)"
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                amt = Decimal("0.00")
            cat_prior[cat] = cat_prior.get(cat, Decimal("0")) + amt

    cat_budgets: dict[str, list[dict]] = {}
    for b in budgets:
        if b.scope_type == "category" and b.scope_slug:
            consumption = await ledger.get_budget_consumption(b.budget_id)
            try:
                cap = Decimal(b.amount or "0.00")
                spent = Decimal(consumption.get("spent", "0.00") or "0.00")
                pct = float(spent / cap) if cap > 0 else 0.0
            except Exception:
                pct = 0.0
            cat_budgets.setdefault(b.scope_slug, []).append({
                "budget_id": b.budget_id,
                "period": b.period,
                "amount": b.amount,
                "currency": b.currency,
                "spent": consumption.get("spent", "0.00"),
                "percent_consumed": pct,
            })

    by_category: list[dict] = []
    for cat, bucket in cat_now.items():
        primary_total = max(bucket["spend"].values()) if bucket["spend"] else Decimal("0")
        primary_cur = ""
        for cur, amt in bucket["spend"].items():
            if amt == primary_total:
                primary_cur = cur
                break
        prior_total = cat_prior.get(cat, Decimal("0"))
        delta_pct = 0.0
        if prior_total > 0:
            delta_pct = float((primary_total - prior_total) / prior_total)
        elif primary_total > 0:
            delta_pct = 1.0
        top_merch = max(bucket["merchants"].items(), key=lambda kv: kv[1], default=("", Decimal("0")))
        top_proj = max(bucket["projects"].items(), key=lambda kv: kv[1], default=("", Decimal("0")))
        by_category.append({
            "slug": cat,
            "spend": [
                {"currency": cur, "total": f"{amt:.2f}"}
                for cur, amt in sorted(bucket["spend"].items())
            ],
            "primary_currency": primary_cur,
            "primary_total": f"{primary_total:.2f}",
            "txn_count": len(bucket["txns"]),
            "prior_total": f"{prior_total:.2f}",
            "mom_delta_pct": delta_pct,
            "top_merchant": top_merch[0] or "",
            "top_project": top_proj[0] or "",
            "budgets": cat_budgets.get(cat, []),
        })
    by_category.sort(
        key=lambda c: Decimal(c["primary_total"] or "0"),
        reverse=True,
    )

    # ── by_month (12-month series, newest-last) ────────────────────
    # Anchor: when period is YYYY-MM, anchor on that month; otherwise
    # ("all", "yearly", YYYY, etc.) anchor on today's YYYY-MM so the chart
    # always shows the most recent N months relative to NOW.
    months_back = max(1, min(months_back, 24))
    if len(period) == 7 and period[4] == "-":
        anchor_ym = period
    else:
        anchor_ym = today.strftime("%Y-%m")
    series: list[dict] = []
    if anchor_ym:
        for i in range(months_back - 1, -1, -1):
            ym = _shift_month(anchor_ym, -i)
            month_totals: dict[str, Decimal] = {}
            month_count = 0
            for t in all_verified:
                if not _txn_falls_in_month(t.txn_date, ym):
                    continue
                cur = (t.currency or "").upper() or "—"
                try:
                    total = Decimal(t.total or "0.00")
                except Exception:
                    total = Decimal("0.00")
                month_totals[cur] = month_totals.get(cur, Decimal("0")) + total
                month_count += 1
            series.append({
                "month": ym,
                "spend": [
                    {"currency": cur, "total": f"{amt:.2f}"}
                    for cur, amt in sorted(month_totals.items())
                ],
                "txn_count": month_count,
            })

    return {
        "period": period,
        "prior_period": prior,
        "by_project": by_project,
        "by_category": by_category,
        "by_month": series,
        "total_projects": len(by_project),
        "total_categories": len(by_category),
    }


# ────────────────────────────────────────────────────────────────────
# Analytics — year-over-year, trend, forecast, yearly insights
# ────────────────────────────────────────────────────────────────────
@router.get("/analytics")
async def finance_analytics_view(request: Request, year: int = 0) -> dict:
    """Year-over-year comparison, trailing trend, forecast, yearly insights.

    ``year`` 0/omitted = the current year; a past year returns the same
    comparison shapes with the forecast honestly refused
    (``reason: not_current_year``). All figures per-currency, no FX.

    ONE aggregation path (``finance.analytics.build_spend_analytics``)
    shared with the ``finance_analytics`` agent tool and the dashboard's
    Year-in-review section (Rule 25) — strategy knobs come from the
    spend-analytics skill YAML, so tuning is a config edit, never code.

    Perf: 15s TTL cache per year, single-flight, invalidated together with
    the summary cache on every ledger mutation.
    """
    from agntspace.finance.analytics import build_spend_analytics, load_analytics_config

    year = year if year > 0 else 0
    cache_key = (app_cache_key(request.app), "analytics", year)
    ledger = _ledger(request)
    revision = await ledger.cache_revision()
    now = _time_finance.monotonic()
    cached = _FINANCE_ANALYTICS_CACHE.get(cache_key)
    if cached and revision is not None and cached.get("revision") == revision and (now - cached["ts"]) < _FINANCE_SUMMARY_TTL and cached.get("data") is not None:
        return cached["data"]

    async with _FINANCE_ANALYTICS_LOCK:
        revision = await ledger.cache_revision()
        cached = _FINANCE_ANALYTICS_CACHE.get(cache_key)
        if cached and revision is not None and cached.get("revision") == revision and (_time_finance.monotonic() - cached["ts"]) < _FINANCE_SUMMARY_TTL and cached.get("data") is not None:
            return cached["data"]
        ledger = _ledger(request)
        config = load_analytics_config(getattr(request.app.state, "skills", None))
        data = await build_spend_analytics(
            ledger, config=config, year=year or None,
        )
        _FINANCE_ANALYTICS_CACHE[cache_key] = {
            "ts": _time_finance.monotonic(), "data": data, "revision": revision,
        }
        return data


# ────────────────────────────────────────────────────────────────────
# Follow-ups — actionable signals that need attention
# ────────────────────────────────────────────────────────────────────
@router.get("/follow-ups")
async def finance_follow_ups(request: Request) -> dict:
    """Return actionable signals: things the user should look at.

    Five types, each turning passive financial data into something that
    can be acted on:

      1. ``unattributed_txn`` — verified txns missing project AND any
         line-item categorization. User probably forgot to categorize.
      2. ``old_drafts`` — drafts pending approval > 7 days. Forgotten.
      3. ``project_no_budget`` — projects with ≥ 5 verified txns this
         year but no budget. User probably should add one.
      4. ``budget_near_cap`` — current-period budgets in the
         budget-track thresholds.yaml ``near_cap`` band (approaching the
         cap, not yet over it). Likely to bust. Band boundaries are the
         SAME YAML the alert engine and /summary read — one definition
         of "near cap" everywhere (Rule 12/20). Without a thresholds
         YAML the detector stays silent rather than guess.
      5. ``category_spike`` — category spend this month > 2× mean of
         prior 3 months AND > 1.0 in primary currency.

    Each item carries severity (high/medium/low), a count, a summary,
    examples (slugs/ids/dates the user can click into), and an
    ``action_url`` deep-link that opens the relevant view filtered
    accordingly.
    """
    return await _revision_cached(
        request, ("follow-ups",), lambda: _build_finance_follow_ups(request),
    )


async def _build_finance_follow_ups(request: Request) -> dict:
    from datetime import UTC, datetime, timedelta
    from decimal import Decimal

    from agntspace.infra.timezone import now_local

    ledger = _ledger(request)
    # Two clocks, deliberately. ``now_utc`` is an instant, compared against the
    # UTC-rendered created_at column. ``today_local`` is the user's calendar,
    # bracketing txn_date and budget periods.
    now_utc = datetime.now(UTC)
    today_local = now_local()
    today_str = today_local.strftime("%Y-%m-%d")
    this_month = today_local.strftime("%Y-%m")

    items: list[dict] = []

    # ── 1. unattributed_txn ───────────────────────────────────────
    # A txn is unattributed only when it has NEITHER a txn-level nor any
    # item-level project, AND no item carries a category. Users frequently
    # attribute at the line-item level (every line on a receipt → same
    # project), and that work shouldn't be flagged as "unattributed".
    # Spend rows only — an income or transfer row legitimately has no
    # category/project, and nagging the user to categorize their salary
    # is noise, not a follow-up.
    from agntspace.finance.ledger import load_verified
    from agntspace.finance.types import is_spend_type as _is_spend_fu

    # The WHOLE verified ledger: this read was capped at the newest 2,000
    # rows, so every count below stopped at the cap (Rule 20). It is the
    # same revision-cached snapshot the rest of the dashboard walks.
    verified = [
        t for t in await load_verified(ledger)
        if _is_spend_fu(getattr(t, "txn_type", None))
    ]
    unattributed_examples: list[dict] = []
    unattributed_total = 0
    for t in verified:
        has_txn_project = bool(t.project_slug)
        has_item_project = any(
            getattr(item, "project_slug", None) for item in (t.items or ())
        )
        has_category = any(item.category_slug for item in (t.items or ()))
        if not has_txn_project and not has_item_project and not has_category:
            unattributed_total += 1
            if len(unattributed_examples) < 5:
                unattributed_examples.append({
                    "txn_id": t.txn_id,
                    "merchant_slug": t.merchant_slug,
                    "date": t.txn_date,
                    "total": t.total,
                    "currency": t.currency,
                })
    if unattributed_total > 0:
        items.append({
            "kind": "unattributed_txn",
            "severity": "medium" if unattributed_total >= 5 else "low",
            "count": unattributed_total,
            "summary": (
                f"{unattributed_total} verified transaction{'s' if unattributed_total != 1 else ''} "
                f"with no project and no category"
            ),
            "examples": unattributed_examples,
            "action_url": "/finance/ledger?unattributed=1",
            "action_label": "Categorize them",
        })

    # ── 2. old_drafts ─────────────────────────────────────────────
    drafts = await ledger.list_transactions(status="draft", limit=500)
    cutoff_iso = (now_utc - timedelta(days=7)).isoformat(timespec="seconds")
    old_drafts: list[dict] = []
    for d in drafts:
        if d.created_at and d.created_at < cutoff_iso:
            old_drafts.append({
                "txn_id": d.txn_id,
                "merchant_slug": d.merchant_slug,
                "date": d.txn_date,
                "total": d.total,
                "currency": d.currency,
                "created_at": d.created_at,
            })
    if old_drafts:
        old_drafts.sort(key=lambda d: d["created_at"])  # oldest first
        items.append({
            "kind": "old_drafts",
            "severity": "high" if len(old_drafts) >= 5 else "medium",
            "count": len(old_drafts),
            "summary": (
                f"{len(old_drafts)} draft{'s' if len(old_drafts) != 1 else ''} "
                f"pending approval > 7 days"
            ),
            "examples": old_drafts[:5],
            "action_url": "/finance/ledger?status=draft",
            "action_label": "Review drafts",
        })

    # ── 3. project_no_budget ──────────────────────────────────────
    # Look at txns from the last year so we don't bug user about
    # projects that were active 3 years ago and are now dormant.
    # Counts each distinct effective project per txn (items > txn).
    one_year_ago = (today_local - timedelta(days=365)).strftime("%Y-%m-%d")
    proj_txn_count: dict[str, int] = {}
    for t in verified:
        if not t.txn_date or t.txn_date < one_year_ago:
            continue
        slugs_for_txn: set[str] = set()
        for item in (t.items or ()):
            ip = getattr(item, "project_slug", None) or t.project_slug
            if ip:
                slugs_for_txn.add(ip)
        # Headless txn: just use txn-level
        if not slugs_for_txn and t.project_slug:
            slugs_for_txn.add(t.project_slug)
        for slug in slugs_for_txn:
            proj_txn_count[slug] = proj_txn_count.get(slug, 0) + 1
    budgets = await ledger.list_budgets()
    projects_with_budget = {
        b.scope_slug for b in budgets if b.scope_type == "project" and b.scope_slug
    }
    no_budget_projects = sorted(
        [
            (slug, count)
            for slug, count in proj_txn_count.items()
            if slug not in projects_with_budget and count >= 5
        ],
        key=lambda kv: -kv[1],
    )
    if no_budget_projects:
        items.append({
            "kind": "project_no_budget",
            "severity": "low",
            "count": len(no_budget_projects),
            "summary": (
                f"{len(no_budget_projects)} project{'s' if len(no_budget_projects) != 1 else ''} "
                f"with active spend but no budget"
            ),
            "examples": [
                {"project_slug": slug, "txn_count_12mo": count}
                for slug, count in no_budget_projects[:5]
            ],
            "action_url": "/finance/budgets",
            "action_label": "Add a budget",
        })

    # ── 4. budget_near_cap ────────────────────────────────────────
    # Only fires for current-period budgets (period matches today's
    # YYYY-MM / YYYY-Qn / YYYY OR period is rolling). The band comes from
    # budget-track/config/thresholds.yaml via the alert engine's own
    # classifier — this detector was the LAST surface with a private
    # hardcoded band (0.75-0.99 vs the YAML's near_cap), so /summary,
    # the alerts, and this follow-up could give three different answers
    # to "is this budget near cap" (Rule 12/20). No thresholds YAML →
    # the detector stays silent; a guessed band is worse than none.
    from agntspace.finance.budget_alerts import classify_budget_band

    _band_thresholds: dict = {}
    _skills_loader = getattr(request.app.state, "skills", None)
    if _skills_loader is not None:
        try:
            _band_cfg = _skills_loader.load_skill_config_file(
                "budget-track", "thresholds.yaml",
            )
            if isinstance(_band_cfg, dict) and isinstance(_band_cfg.get("thresholds"), dict):
                _band_thresholds = _band_cfg["thresholds"]
        except Exception:
            log.debug("budget-track thresholds unreadable for follow-ups", exc_info=True)

    near_cap: list[dict] = []
    near_cap_label = "near cap"
    if _band_thresholds:
        for b in budgets:
            try:
                cap = Decimal(b.amount or "0.00")
            except Exception:
                cap = Decimal("0")
            if cap == Decimal("0"):
                continue
            # Is this budget's period the current one?
            from agntspace.finance.ledger import _period_includes_date
            is_current = _period_includes_date(b.period, today_str)
            if not is_current:
                continue
            consumption = await ledger.get_budget_consumption(b.budget_id)
            try:
                spent = Decimal(consumption.get("spent", "0.00") or "0.00")
                pct = float(spent / cap) if cap > 0 else 0.0
            except Exception:
                pct = 0.0
            band_name, band_cfg = classify_budget_band(pct, _band_thresholds)
            if band_name != "near_cap":
                continue  # on_track = nothing to say; at/over cap = alert territory
            near_cap_label = str(band_cfg.get("label", near_cap_label))
            near_cap.append({
                "budget_id": b.budget_id,
                "period": b.period,
                "scope_type": b.scope_type,
                "scope_slug": b.scope_slug,
                "category_slug": b.category_slug,
                "amount": b.amount,
                "currency": b.currency,
                "spent": consumption.get("spent", "0.00"),
                "percent_consumed": pct,
            })
    if near_cap:
        items.append({
            "kind": "budget_near_cap",
            "severity": "medium",
            "count": len(near_cap),
            "summary": (
                f"{len(near_cap)} budget{'s' if len(near_cap) != 1 else ''} "
                f"{near_cap_label} mid-period"
            ),
            "examples": near_cap[:5],
            "action_url": "/finance/budgets",
            "action_label": "Review budgets",
        })

    # ── 5. category_spike ─────────────────────────────────────────
    # Compare this month's per-category total to the mean of prior 3.
    # Only flag when this-month > 2 × mean AND > 1.0 in any currency.
    cat_this: dict[str, Decimal] = {}
    cat_prior_3: dict[str, list[Decimal]] = {}
    for t in verified:
        if not t.txn_date:
            continue
        for item in (t.items or ()):
            cat = item.category_slug
            if not cat:
                continue
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                continue
            if t.txn_date.startswith(this_month + "-"):
                cat_this[cat] = cat_this.get(cat, Decimal("0")) + amt
            else:
                # Check prior 3 months
                for i in range(1, 4):
                    ym = _shift_month(this_month, -i)
                    if t.txn_date.startswith(ym + "-"):
                        cat_prior_3.setdefault(cat, []).append(amt)
                        break
    spikes: list[dict] = []
    for cat, this_total in cat_this.items():
        if this_total <= Decimal("1.0"):
            continue
        prior_amounts = cat_prior_3.get(cat, [])
        if len(prior_amounts) < 3:
            # Not enough history — don't flag (might just be a new category)
            continue
        prior_sum = sum(prior_amounts, Decimal("0"))
        prior_mean = prior_sum / Decimal(len(prior_amounts))
        if prior_mean == Decimal("0"):
            continue
        ratio = float(this_total / prior_mean)
        if ratio >= 2.0:
            spikes.append({
                "category_slug": cat,
                "this_month_total": f"{this_total:.2f}",
                "prior_3mo_mean": f"{prior_mean:.2f}",
                "ratio": ratio,
            })
    if spikes:
        spikes.sort(key=lambda s: -s["ratio"])
        items.append({
            "kind": "category_spike",
            "severity": "medium",
            "count": len(spikes),
            "summary": (
                f"{len(spikes)} categor{'ies' if len(spikes) != 1 else 'y'} "
                f"spending > 2× the prior 3-month average this month"
            ),
            "examples": spikes[:5],
            "action_url": "/finance/ledger",
            "action_label": "Review category spend",
        })

    return {
        "items": items,
        "total": len(items),
        "high_count": sum(1 for it in items if it["severity"] == "high"),
        "medium_count": sum(1 for it in items if it["severity"] == "medium"),
        "low_count": sum(1 for it in items if it["severity"] == "low"),
    }


# ────────────────────────────────────────────────────────────────────
# Per-project drill-down — Phase 3 starter
# ────────────────────────────────────────────────────────────────────
# Kinds the ledger already stores. Anything else, including a blank, is
# "unspecified" so a chip never invents a type the document did not name.
_PROJECT_DOCUMENT_KINDS = (  # arch:deterministic — closed document_type vocabulary from finance/types.py, a schema enum not a content policy
    "receipt",
    "invoice",
    "credit_note",
    "refund",
    "other",
    "unspecified",
)


def _project_document_kind(txn: object) -> str:
    raw = str(getattr(txn, "document_type", "") or "").strip().lower()
    if raw in _PROJECT_DOCUMENT_KINDS and raw != "unspecified":
        return raw
    return "unspecified"


def _project_enum_value(value: object) -> str:
    if value is None:
        return ""
    inner = getattr(value, "value", None)
    if isinstance(inner, str):
        return inner
    return str(value)


def _project_money(raw: object):
    from decimal import Decimal, InvalidOperation

    try:
        return Decimal(str(raw if raw not in (None, "") else "0"))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _project_cost_row(txn: object) -> dict:
    items = getattr(txn, "items", None) or ()
    return {
        "txn_id": getattr(txn, "txn_id", ""),
        "txn_date": getattr(txn, "txn_date", ""),
        "merchant_slug": getattr(txn, "merchant_slug", ""),
        "currency": getattr(txn, "currency", ""),
        "total": getattr(txn, "total", ""),
        "item_count": len(items),
        "audit_flags": list(getattr(txn, "audit_flags", []) or []),
        "document_type": _project_document_kind(txn),
        "receipt_number": getattr(txn, "receipt_number", "") or "",
        "due_date": getattr(txn, "due_date", "") or "",
        "status": _project_enum_value(getattr(txn, "status", "")),
        "payment_status": _project_enum_value(getattr(txn, "payment_status", "")),
    }


def _project_document_totals(txns: list) -> list[dict]:
    """Counts and per-currency spend for every verified document kind.

    The totals walk the full verified fetch, not the recent slice, so a
    chip of 2 is 2 documents and not "2 of the 50 we happened to return".
    """
    buckets: dict[str, dict] = {
        kind: {"count": 0, "spend": {}} for kind in _PROJECT_DOCUMENT_KINDS
    }
    for txn in txns:
        bucket = buckets[_project_document_kind(txn)]
        bucket["count"] += 1
        currency = (getattr(txn, "currency", "") or "").upper() or "—"
        spend = bucket["spend"]
        spend[currency] = spend.get(currency, _project_money("0")) + _project_money(
            getattr(txn, "total", "0")
        )
    out: list[dict] = []
    for kind in _PROJECT_DOCUMENT_KINDS:
        bucket = buckets[kind]
        if bucket["count"] == 0:
            continue
        out.append({
            "kind": kind,
            "count": bucket["count"],
            "spend": [
                {"currency": currency, "total": f"{amount:.2f}"}
                for currency, amount in sorted(bucket["spend"].items())
            ],
        })
    return out


@router.get("/projects/{project_slug}/detail")
async def finance_project_detail(
    request: Request,
    project_slug: str,
    months_back: int = 12,
    txn_limit: int = 50,
    offset: int = 0,
) -> dict:
    """One-shot project-detail endpoint for /finance/projects/{slug}.

    Bundles everything the drill-down page and the project-information
    costs section need into a single round-trip: summary totals, a monthly
    spend series, top categories, top merchants, linked budgets, verified
    receipts and invoices grouped by document type, and drafts still
    waiting for approval.

    Verified spend, the monthly series, and ``summary.txn_count`` ignore
    drafts. Document-type counts cover every verified row that was loaded,
    not the ``txn_limit`` slice. All multi-currency rows are kept separate
    (no FX). 404 when the slug has no verified transactions, no drafts,
    AND no linked budgets — distinguishes a typo'd slug from a project
    that only has a pending invoice.
    """
    from decimal import Decimal

    from agntspace.infra.timezone import now_local

    project_slug = (project_slug or "").strip()
    if not project_slug:
        raise HTTPException(status_code=400, detail="project_slug is required")

    ledger = _ledger(request)
    months_back = max(1, min(months_back, 24))
    txn_limit = max(1, min(txn_limit, 500))
    offset = max(0, offset)

    # A parent project's page covers its sub-projects too: the ledger filter
    # is the project and its sub-projects, and a receipt touching two of them
    # is one row. Budgets and split-receipt notes below stay this project's own.
    from agntspace.finance.project_tree import load_project_tree

    tree = await load_project_tree(getattr(request.app.state, "project_service", None))
    scope = tree.scope(project_slug)
    project_filter = scope if len(scope) > 1 else project_slug

    # All verified txns for this project (no date filter — full history)
    project_txns = await ledger.list_transactions(
        status="verified",
        project_slug=project_filter,
        limit=_NO_LIMIT,
    )

    # Drafts stay out of verified spend. They are listed so a project that
    # only has an invoice waiting for approval is not a 404.
    draft_txns = await ledger.list_transactions(
        status="draft",
        project_slug=project_filter,
        limit=_NO_LIMIT,
    )

    # Linked budgets — ANY budget targeting this project_slug
    all_budgets = await ledger.list_budgets()
    project_budgets = [b for b in all_budgets if b.scope_type == "project" and b.scope_slug == project_slug]

    if not project_txns and not project_budgets and not draft_txns:
        raise HTTPException(
            status_code=404,
            detail=f"No transactions or budgets for project: {project_slug}",
        )

    # ── Summary totals ───────────────────────────────────────────
    by_currency: dict[str, Decimal] = {}
    earliest = ""
    latest = ""
    for t in project_txns:
        cur = (t.currency or "").upper() or "—"
        try:
            total = Decimal(t.total or "0.00")
        except Exception:
            total = Decimal("0.00")
        by_currency[cur] = by_currency.get(cur, Decimal("0")) + total
        if t.txn_date:
            if not earliest or t.txn_date < earliest:
                earliest = t.txn_date
            if not latest or t.txn_date > latest:
                latest = t.txn_date

    # ── Top categories ───────────────────────────────────────────
    cat_totals: dict[str, Decimal] = {}
    cat_counts: dict[str, int] = {}
    for t in project_txns:
        for item in (t.items or ()):
            cat = item.category_slug or "(uncategorized)"
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                amt = Decimal("0.00")
            cat_totals[cat] = cat_totals.get(cat, Decimal("0")) + amt
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
    top_categories = [
        {"slug": cat, "total": f"{total:.2f}", "txn_count": cat_counts[cat]}
        for cat, total in sorted(cat_totals.items(), key=lambda kv: -kv[1])[:10]
    ]

    # ── Top merchants ────────────────────────────────────────────
    merch_totals: dict[str, Decimal] = {}
    merch_counts: dict[str, int] = {}
    for t in project_txns:
        if not t.merchant_slug:
            continue
        try:
            total = Decimal(t.total or "0.00")
        except Exception:
            total = Decimal("0.00")
        merch_totals[t.merchant_slug] = merch_totals.get(t.merchant_slug, Decimal("0")) + total
        merch_counts[t.merchant_slug] = merch_counts.get(t.merchant_slug, 0) + 1
    top_merchants = [
        {"slug": m, "total": f"{total:.2f}", "txn_count": merch_counts[m]}
        for m, total in sorted(merch_totals.items(), key=lambda kv: -kv[1])[:10]
    ]

    # ── Monthly series (newest-last) ─────────────────────────────
    # Local: the series anchor is a calendar month over txn_date.
    this_ym = now_local().strftime("%Y-%m")
    series: list[dict] = []
    for i in range(months_back - 1, -1, -1):
        ym = _shift_month(this_ym, -i)
        month_totals: dict[str, Decimal] = {}
        month_count = 0
        for t in project_txns:
            if not _txn_falls_in_month(t.txn_date, ym):
                continue
            cur = (t.currency or "").upper() or "—"
            try:
                total = Decimal(t.total or "0.00")
            except Exception:
                total = Decimal("0.00")
            month_totals[cur] = month_totals.get(cur, Decimal("0")) + total
            month_count += 1
        series.append({
            "month": ym,
            "spend": [
                {"currency": cur, "total": f"{amt:.2f}"}
                for cur, amt in sorted(month_totals.items())
            ],
            "txn_count": month_count,
        })

    # ── Linked budgets with consumption ──────────────────────────
    budgets_out: list[dict] = []
    for b in project_budgets:
        consumption = await ledger.get_budget_consumption(b.budget_id)
        try:
            cap = Decimal(b.amount or "0.00")
            spent = Decimal(consumption.get("spent", "0.00") or "0.00")
            pct = float(spent / cap) if cap > 0 else 0.0
        except Exception:
            pct = 0.0
        budgets_out.append({
            "budget_id": b.budget_id,
            "period": b.period,
            "amount": b.amount,
            "currency": b.currency,
            "category_slug": b.category_slug,
            "spent": consumption.get("spent", "0.00"),
            "txn_count": consumption.get("txn_count", 0),
            "percent_consumed": pct,
        })

    # ── Recent transactions (newest-first, capped) ───────────────
    project_txns.sort(key=lambda t: (t.txn_date or "", t.txn_id), reverse=True)
    recent_out = [_project_cost_row(t) for t in project_txns[offset:offset + txn_limit]]
    by_document_type = _project_document_totals(project_txns)

    draft_txns.sort(key=lambda t: (t.txn_date or "", t.txn_id), reverse=True)
    pending_out = [_project_cost_row(t) for t in draft_txns[:txn_limit]]

    return {
        "project_slug": project_slug,
        "title": tree.title(project_slug),
        "parent": tree.parent_of.get(project_slug, ""),
        "parent_title": tree.title(tree.parent_of[project_slug]) if project_slug in tree.parent_of else "",
        # The sub-projects whose receipts are included above (empty when none).
        "sub_projects": [
            {"slug": child, "title": tree.title(child)}
            for child in tree.children_of.get(project_slug, ())
        ],
        "summary": {
            "spend": [
                {"currency": cur, "total": f"{total:.2f}"}
                for cur, total in sorted(by_currency.items())
            ],
            "txn_count": len(project_txns),
            "earliest_date": earliest,
            "latest_date": latest,
        },
        "by_month": series,
        "top_categories": top_categories,
        "top_merchants": top_merchants,
        "budgets": budgets_out,
        "has_budget": len(budgets_out) > 0,
        "transactions": recent_out,
        "total_transactions": len(project_txns),
        "has_more_transactions": offset + len(recent_out) < len(project_txns),
        "by_document_type": by_document_type,
        "pending": pending_out,
        "pending_total": len(draft_txns),
        "has_more_pending": len(draft_txns) > txn_limit,
        # Receipts filed HERE whose line items are attributed elsewhere. A
        # receipt with every line moved contributes nothing to this project's
        # items while still being filed under it — correct, and silent, which
        # reads as the receipt having been forgotten. Naming it is the whole
        # point; the counts come from the ledger's shared helper so this page,
        # the agent tool and any future surface answer identically.
        "split_receipts": await ledger.project_header_divergence(project_slug),
    }


# ────────────────────────────────────────────────────────────────────
# Recurring transactions — Phase 3
# ────────────────────────────────────────────────────────────────────
@router.get("/recurring")
async def finance_recurring(
    request: Request,
    min_occurrences: int = 3,
    day_tolerance: int = 5,
) -> dict:
    """List detected recurring charges (subscriptions, repeated payments).

    Pure deterministic detector — walks verified txns, groups by merchant,
    classifies cadence (weekly/monthly/quarterly/yearly), checks interval
    + amount stability. Returns charges sorted by estimated annual cost
    descending so the UI leads with biggest spend.

    Tunable knobs (defaults safe):
      - ``min_occurrences``: how many charges before "pattern" is real
        (default 3 — below this is just two coincidences).
      - ``day_tolerance``: stdev floor for "stable interval" classification.
    """
    from agntspace.finance.ledger import load_verified
    from agntspace.finance.recurring import days_until, detect_recurring_charges
    from agntspace.finance.types import is_spend_type as _is_spend

    ledger = _ledger(request)

    async def _build() -> dict:
        # A recurring INCOME (salary) is real but is not a "recurring charge" —
        # spend rows only, same axis as every other consumption surface.
        verified = [
            t for t in await load_verified(ledger)
            if _is_spend(getattr(t, "txn_type", None))
        ]
        # Pure CPU over the whole ledger: off the event loop.
        detected = await asyncio.to_thread(
            detect_recurring_charges,
            verified,
            min_occurrences=max(2, min_occurrences),
            day_tolerance=max(1, day_tolerance),
        )
        charges = [r.to_dict() for r in detected]
        # Add days_until_next for the UI's "due in N days" badge
        for c in charges:
            c["days_until_next"] = days_until(c["predicted_next_date"])
        return {
            "items": charges,
            "total": len(charges),
            "params": {
                "min_occurrences": min_occurrences,
                "day_tolerance": day_tolerance,
            },
        }

    return await _revision_cached(request, ("recurring", min_occurrences, day_tolerance), _build)


# ────────────────────────────────────────────────────────────────────
# Spending insights — Phase 3
# ────────────────────────────────────────────────────────────────────
@router.get("/insights")
async def finance_insights(request: Request) -> dict:
    """Deterministic narrative bullets for the dashboard insights panel.

    Computes "what's interesting" from the verified history: spending
    velocity, top category change vs prior month, largest single expense,
    unattributed alerts, recurring subscriptions, quiet projects. v1 is
    purely deterministic — no LLM. Returns up to 8 insights, sorted by
    importance (warns first, info last).
    """
    from agntspace.finance.insights import compute_insights
    from agntspace.finance.ledger import load_verified
    from agntspace.finance.recurring import detect_recurring_charges
    from agntspace.finance.types import is_spend_type as _is_spend

    ledger = _ledger(request)

    # Known project slugs — for the "quiet project" insight. Derive from
    # the projects service when wired (so the heuristic doesn't fire on
    # one-off slugs the user typed in once and never used again).
    project_slugs_known: set[str] = set()
    project_svc = getattr(request.app.state, "project_service", None)
    if project_svc is not None:
        try:
            projects = await project_svc.list_projects()
            for p in projects:
                slug = p.get("slug", "") if isinstance(p, dict) else getattr(p, "slug", "")
                if slug:
                    project_slugs_known.add(slug)
        except Exception:
            log.debug("project list failed; skipping quiet_project insight")

    async def _build() -> dict:
        # Monthly insights speak about SPENDING — the money-flow axis keeps
        # income/transfer/loan rows out (yearly cash-flow insights live in
        # /analytics, which sees all types).
        verified = [
            t for t in await load_verified(ledger)
            if _is_spend(getattr(t, "txn_type", None))
        ]

        def _compute() -> list:
            # Recurring charges feed the recurring-subscription insight
            recurring = detect_recurring_charges(verified, min_occurrences=3)
            return compute_insights(
                verified,
                recurring_charges=recurring,
                project_slugs_known=project_slugs_known or None,
            )

        # Pure CPU over the whole ledger: off the event loop.
        insights = await asyncio.to_thread(_compute)
        return {
            "items": [i.to_dict() for i in insights],
            "total": len(insights),
        }

    # The project list is not in the ledger, so it is part of the key.
    return await _revision_cached(
        request, ("insights", tuple(sorted(project_slugs_known))), _build,
    )


# ────────────────────────────────────────────────────────────────────
# Apply merchant defaults to historical transactions — Phase 3 rule UI
# ────────────────────────────────────────────────────────────────────
@router.post("/merchants/{merchant_slug}/apply-defaults")
async def apply_merchant_defaults(
    request: Request,
    merchant_slug: str,
    body: ApplyDefaultsRequest,
) -> dict:
    """Set merchant default category/project AND apply retroactively.

    Two-in-one workflow ("custom rule"): pick a category/project on a
    Bauhaus receipt, click "Apply to all from Bauhaus" → every historical
    Bauhaus txn gets the same attribution + future receipts auto-fill via
    the SuggestionEngine's Layer A merchant-default path.

    ``apply_to_history=False`` only updates the merchant record (the
    "going-forward only" mode for users who've already manually
    categorized historical txns and don't want to overwrite them).

    PENDING DRAFTS refresh in BOTH modes: a draft is the "going-forward"
    part of the ledger that already landed, and it's exactly where the
    user is looking when they train a merchant. The sweep uses the
    SuggestionEngine's ``category_refreshable`` rule — user-touched lines
    are never overwritten; only empty slots and the engine's own stale
    stamps (``merchant_default`` / ``llm``) pick up the new default.

    Returns counts: ``{updated_txns, updated_items, merchant_updated,
    refreshed_draft_items}``.
    """
    merchants_svc = _merchants(request)
    ledger = _ledger(request)

    existing = await merchants_svc.get(merchant_slug)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Merchant not found: {merchant_slug}")

    # Update merchant record — empty string CLEARS the default.
    # `None` means "leave unchanged" (per the request shape).
    new_category = body.category_slug if body.category_slug is not None else existing.default_category
    new_project = body.project_slug if body.project_slug is not None else existing.default_project
    await merchants_svc.upsert_merchant(
        slug=merchant_slug,
        canonical_name=existing.canonical_name,
        aliases=list(existing.aliases),
        country=existing.country,
        default_category=new_category,
        default_project=new_project,
        notes=existing.notes,
        tax_id=existing.tax_id,
    )

    # Pending-draft category refresh (both modes) — completes the training
    # loop: "Systembolaget is always alcohol" must reach the draft sitting
    # in review, not just future receipts + verified history. Stamped
    # ``merchant_default`` (NOT ``user``) so the suggestion is graded by
    # the Bayesian trust diff at approval like any other Layer-A fill.
    from agntspace.finance.suggestions import category_refreshable

    refreshed_draft_items = 0
    if body.category_slug:
        drafts = await ledger.list_transactions(
            status="draft",
            merchant_slug=merchant_slug,
            limit=10000,
        )
        for t in drafts:
            for item in (t.items or ()):
                if not category_refreshable(item, body.category_slug):
                    continue
                ok = await ledger.update_line_item(
                    item.item_id,
                    category_slug=body.category_slug,
                    category_source="merchant_default",
                )
                if ok:
                    refreshed_draft_items += 1

    if not body.apply_to_history:
        return {
            "ok": True,
            "merchant_slug": merchant_slug,
            "updated_txns": 0,
            "updated_items": 0,
            "merchant_updated": True,
            "applied_to_history": False,
            "refreshed_draft_items": refreshed_draft_items,
        }

    # Walk every verified txn for this merchant. Set txn-level project +
    # every line-item's category. Source = "user" (treat user clicking
    # "apply to all" as a deliberate manual choice, not an override of
    # an agent suggestion).
    updated_txns = 0
    updated_items = 0
    txns = await ledger.list_transactions(
        status="verified",
        merchant_slug=merchant_slug,
        limit=10000,
    )
    for t in txns:
        meta_changes = False
        # Apply project_slug at txn level when caller passed a project
        if body.project_slug is not None:
            await ledger.update_transaction_meta(
                t.txn_id,
                project_slug=body.project_slug,
                project_source="user",
            )
            meta_changes = True
        # Apply category to every line item when caller passed a category
        if body.category_slug is not None:
            for item in (t.items or ()):
                ok = await ledger.update_line_item(
                    item.item_id,
                    category_slug=body.category_slug,
                    category_source="user",
                )
                if ok:
                    updated_items += 1
        if meta_changes or body.category_slug is not None:
            updated_txns += 1

    return {
        "ok": True,
        "merchant_slug": merchant_slug,
        "updated_txns": updated_txns,
        "updated_items": updated_items,
        "merchant_updated": True,
        "applied_to_history": True,
        "refreshed_draft_items": refreshed_draft_items,
    }


# ────────────────────────────────────────────────────────────────────
# Per-category drill-down — mirrors per-project drill-down
# ────────────────────────────────────────────────────────────────────
@router.get("/categories/{category_slug}/detail")
async def finance_category_detail(
    request: Request,
    category_slug: str,
    months_back: int = 12,
    txn_limit: int = 50,
    offset: int = 0,
) -> dict:
    """One-shot category-detail endpoint for /finance/categories/{slug}.

    Mirrors the project drill-down: summary totals, 12-month series, top
    merchants, top projects, linked budgets, recent transactions.

    Categories live at line-item level (each LineItem has category_slug).
    A "transaction matches" iff any of its items has the given category.
    Item amounts are attributed to the category; merchant/project rollups
    use the txn's merchant + the item's effective project (item.project_slug
    OR txn.project_slug). Special slug ``(uncategorized)`` matches items
    with empty category_slug.

    Returns 404 when the slug has neither matching transactions nor any
    linked budget — distinguishes a typo'd slug from real-but-empty.
    """
    from decimal import Decimal

    from agntspace.infra.timezone import now_local

    category_slug = (category_slug or "").strip()
    if not category_slug:
        raise HTTPException(status_code=400, detail="category_slug is required")

    ledger = _ledger(request)
    months_back = max(1, min(months_back, 24))
    txn_limit = max(1, min(txn_limit, 500))
    offset = max(0, offset)

    # Category lives on line items: the ledger selects, in SQL, the
    # transactions with at least one line in this category ("(uncategorized)"
    # = a line with none), with no cap. The sums below then count only the
    # matching lines. This used to load every verified transaction (capped
    # at 10,000) and filter here.
    def _item_matches(item: Any) -> bool:
        slug = item.category_slug or "(uncategorized)"
        return slug == category_slug

    matching_txns = await ledger.list_transactions(
        status="verified", category_slug=category_slug, limit=_NO_LIMIT,
    )

    # Linked budgets — any budget targeting this category slug
    all_budgets = await ledger.list_budgets()
    cat_budgets = [
        b for b in all_budgets
        if b.scope_type == "category" and b.scope_slug == category_slug
    ]

    if not matching_txns and not cat_budgets:
        raise HTTPException(
            status_code=404,
            detail=f"No transactions or budgets for category: {category_slug}",
        )

    # ── Summary totals ───────────────────────────────────────────
    # We sum LINE-ITEM amounts (not txn totals) so a Bauhaus receipt with
    # one "tools" item and one "groceries" item only counts the tools amount.
    by_currency: dict[str, Decimal] = {}
    earliest = ""
    latest = ""
    for t in matching_txns:
        cur = (t.currency or "").upper() or "—"
        for item in (t.items or ()):
            if not _item_matches(item):
                continue
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                amt = Decimal("0.00")
            by_currency[cur] = by_currency.get(cur, Decimal("0")) + amt
        if t.txn_date:
            if not earliest or t.txn_date < earliest:
                earliest = t.txn_date
            if not latest or t.txn_date > latest:
                latest = t.txn_date

    # ── Top merchants ────────────────────────────────────────────
    merch_totals: dict[str, Decimal] = {}
    merch_counts: dict[str, int] = {}
    for t in matching_txns:
        if not t.merchant_slug:
            continue
        # Sum only the matching items' amounts for this merchant
        item_total = Decimal("0")
        for item in (t.items or ()):
            if not _item_matches(item):
                continue
            try:
                item_total += Decimal(item.amount or "0.00")
            except Exception:
                continue
        if item_total > 0 or item_total < 0:  # include refunds
            merch_totals[t.merchant_slug] = merch_totals.get(t.merchant_slug, Decimal("0")) + item_total
            merch_counts[t.merchant_slug] = merch_counts.get(t.merchant_slug, 0) + 1
    top_merchants = [
        {"slug": m, "total": f"{total:.2f}", "txn_count": merch_counts[m]}
        for m, total in sorted(merch_totals.items(), key=lambda kv: -kv[1])[:10]
    ]

    # ── Top projects ─────────────────────────────────────────────
    # Effective project per matching item: item.project_slug OR txn.project_slug
    proj_totals: dict[str, Decimal] = {}
    proj_counts: dict[str, int] = {}
    UNATTRIBUTED = "(no project)"
    for t in matching_txns:
        seen_proj: set[str] = set()
        for item in (t.items or ()):
            if not _item_matches(item):
                continue
            slug = (
                getattr(item, "project_slug", None)
                or t.project_slug
                or UNATTRIBUTED
            )
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                amt = Decimal("0.00")
            proj_totals[slug] = proj_totals.get(slug, Decimal("0")) + amt
            seen_proj.add(slug)
        for slug in seen_proj:
            proj_counts[slug] = proj_counts.get(slug, 0) + 1
    top_projects = [
        {"slug": p, "total": f"{total:.2f}", "txn_count": proj_counts[p]}
        for p, total in sorted(proj_totals.items(), key=lambda kv: -kv[1])[:10]
    ]

    # ── Monthly series (newest-last, anchored on today) ──────────
    # Local: the series anchor is a calendar month over txn_date.
    this_ym = now_local().strftime("%Y-%m")
    series: list[dict] = []
    for i in range(months_back - 1, -1, -1):
        ym = _shift_month(this_ym, -i)
        month_totals: dict[str, Decimal] = {}
        month_count = 0
        for t in matching_txns:
            if not _txn_falls_in_month(t.txn_date, ym):
                continue
            cur = (t.currency or "").upper() or "—"
            had_match = False
            for item in (t.items or ()):
                if not _item_matches(item):
                    continue
                had_match = True
                try:
                    month_totals[cur] = month_totals.get(cur, Decimal("0")) + Decimal(item.amount or "0.00")
                except Exception:
                    continue
            if had_match:
                month_count += 1
        series.append({
            "month": ym,
            "spend": [
                {"currency": cur, "total": f"{amt:.2f}"}
                for cur, amt in sorted(month_totals.items())
            ],
            "txn_count": month_count,
        })

    # ── Linked budgets with consumption ──────────────────────────
    budgets_out: list[dict] = []
    for b in cat_budgets:
        consumption = await ledger.get_budget_consumption(b.budget_id)
        try:
            cap = Decimal(b.amount or "0.00")
            spent = Decimal(consumption.get("spent", "0.00") or "0.00")
            remaining = cap - spent
            pct = float(spent / cap) if cap > 0 else 0.0
        except Exception:
            pct = 0.0
            remaining = Decimal("0.00")
        budgets_out.append({
            "budget_id": b.budget_id,
            "period": b.period,
            "amount": b.amount,
            "currency": b.currency,
            "scope_type": b.scope_type,
            "scope_slug": b.scope_slug,
            "spent": consumption.get("spent", "0.00"),
            "remaining": f"{remaining:.2f}",
            "txn_count": consumption.get("txn_count", 0),
            "percent_consumed": pct,
        })

    # ── Recent transactions (newest-first, capped) ───────────────
    matching_txns.sort(key=lambda t: (t.txn_date or "", t.txn_id), reverse=True)
    recent = matching_txns[offset:offset + txn_limit]
    recent_out = [
        {
            "txn_id": t.txn_id,
            "txn_date": t.txn_date,
            "merchant_slug": t.merchant_slug,
            "currency": t.currency,
            "total": t.total,
            "item_count": len(t.items or ()),
            "audit_flags": list(getattr(t, "audit_flags", []) or []),
        }
        for t in recent
    ]

    return {
        "category_slug": category_slug,
        "summary": {
            "spend": [
                {"currency": cur, "total": f"{total:.2f}"}
                for cur, total in sorted(by_currency.items())
            ],
            "txn_count": len(matching_txns),
            "earliest_date": earliest,
            "latest_date": latest,
        },
        "by_month": series,
        "top_merchants": top_merchants,
        "top_projects": top_projects,
        "budgets": budgets_out,
        "has_budget": len(budgets_out) > 0,
        "transactions": recent_out,
        "total_transactions": len(matching_txns),
        "has_more_transactions": offset + len(recent) < len(matching_txns),
    }


# ────────────────────────────────────────────────────────────────────
# Per-merchant convergence inspector — "is this merchant trained?"
# ────────────────────────────────────────────────────────────────────
def _bucket_source(source: str) -> str:
    """Map a category_source/project_source value to a convergence bucket.

    Buckets: ``auto`` (agent applied a default/history/llm suggestion that
    survived), ``corrected`` (user overrode an agent value — the learning
    signal), ``manual`` (user filled an empty slot), ``unassigned``.
    """
    s = (source or "").strip()
    if s in ("merchant_default", "merchant_history", "llm"):
        return "auto"
    if s == "user_override":
        return "corrected"
    if s == "user":
        return "manual"
    return "unassigned"


@router.get("/merchants/{merchant_slug}/detail")
async def finance_merchant_detail(
    request: Request,
    merchant_slug: str,
    months_back: int = 12,
    txn_limit: int = 50,
    offset: int = 0,
) -> dict:
    """One-shot merchant-detail endpoint for /finance/merchants/{slug}.

    Answers "is this merchant trained, and how?" — the convergence
    inspector. Bundles the merchant record (defaults, aliases, tax_id,
    extraction_hints), spend summary + 12-month series + top
    categories/projects (mirrors project-detail), AND convergence stats:
    how many attributions were auto-applied vs corrected by the user.

    Convergence counts BOTH line-item sources (category + project) AND the
    transaction-level project_source — per the 2026-04-29 lesson that
    aggregations blind to line-item data under-report (the data is correct;
    the reads were blind). 404 only when the merchant record doesn't exist.
    """
    from decimal import Decimal

    from agntspace.infra.timezone import now_local

    merchant_slug = (merchant_slug or "").strip()
    if not merchant_slug:
        raise HTTPException(status_code=400, detail="merchant_slug is required")

    merchants_svc = _merchants(request)
    ledger = _ledger(request)
    months_back = max(1, min(months_back, 24))
    txn_limit = max(1, min(txn_limit, 500))
    offset = max(0, offset)

    merchant = await merchants_svc.get(merchant_slug)
    if merchant is None:
        raise HTTPException(
            status_code=404, detail=f"Merchant not found: {merchant_slug}"
        )

    # Full verified history for this merchant (no date filter)
    merchant_txns = await ledger.list_transactions(
        status="verified",
        merchant_slug=merchant_slug,
        limit=_NO_LIMIT,
    )

    # ── Summary totals ───────────────────────────────────────────
    by_currency: dict[str, Decimal] = {}
    earliest = ""
    latest = ""
    for t in merchant_txns:
        cur = (t.currency or "").upper() or "—"
        try:
            total = Decimal(t.total or "0.00")
        except Exception:
            total = Decimal("0.00")
        by_currency[cur] = by_currency.get(cur, Decimal("0")) + total
        if t.txn_date:
            if not earliest or t.txn_date < earliest:
                earliest = t.txn_date
            if not latest or t.txn_date > latest:
                latest = t.txn_date

    # ── Convergence stats ────────────────────────────────────────
    # Walk BOTH line-item sources AND the txn-level project source.
    conv = {"auto": 0, "corrected": 0, "manual": 0, "unassigned": 0}

    def _tally(source: str) -> None:
        conv[_bucket_source(source)] += 1

    for t in merchant_txns:
        for item in (t.items or ()):
            _tally(getattr(item, "category_source", "") or "")
            _tally(getattr(item, "project_source", "") or "")
        _tally(getattr(t, "project_source", "") or "")
    graded = conv["auto"] + conv["corrected"] + conv["manual"]
    # Convergence ratio = how often the agent's suggestion survived vs was
    # corrected. Only computed over GRADED slots (agent-or-user touched);
    # unassigned slots aren't a signal either way.
    agent_touched = conv["auto"] + conv["corrected"]
    accuracy = (conv["auto"] / agent_touched) if agent_touched > 0 else 0.0

    # ── Top categories ───────────────────────────────────────────
    cat_totals: dict[str, Decimal] = {}
    cat_counts: dict[str, int] = {}
    for t in merchant_txns:
        for item in (t.items or ()):
            cat = item.category_slug or "(uncategorized)"
            try:
                amt = Decimal(item.amount or "0.00")
            except Exception:
                amt = Decimal("0.00")
            cat_totals[cat] = cat_totals.get(cat, Decimal("0")) + amt
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
    top_categories = [
        {"slug": cat, "total": f"{total:.2f}", "txn_count": cat_counts[cat]}
        for cat, total in sorted(cat_totals.items(), key=lambda kv: -kv[1])[:10]
    ]

    # ── Top projects ─────────────────────────────────────────────
    proj_totals: dict[str, Decimal] = {}
    proj_counts: dict[str, int] = {}
    for t in merchant_txns:
        proj = t.project_slug or "(unattributed)"
        try:
            total = Decimal(t.total or "0.00")
        except Exception:
            total = Decimal("0.00")
        proj_totals[proj] = proj_totals.get(proj, Decimal("0")) + total
        proj_counts[proj] = proj_counts.get(proj, 0) + 1
    top_projects = [
        {"slug": p, "total": f"{total:.2f}", "txn_count": proj_counts[p]}
        for p, total in sorted(proj_totals.items(), key=lambda kv: -kv[1])[:10]
    ]

    # ── Monthly series (newest-last) ─────────────────────────────
    # Local: the series anchor is a calendar month over txn_date.
    this_ym = now_local().strftime("%Y-%m")
    series: list[dict] = []
    for i in range(months_back - 1, -1, -1):
        ym = _shift_month(this_ym, -i)
        month_totals: dict[str, Decimal] = {}
        month_count = 0
        for t in merchant_txns:
            if not _txn_falls_in_month(t.txn_date, ym):
                continue
            cur = (t.currency or "").upper() or "—"
            try:
                total = Decimal(t.total or "0.00")
            except Exception:
                total = Decimal("0.00")
            month_totals[cur] = month_totals.get(cur, Decimal("0")) + total
            month_count += 1
        series.append({
            "month": ym,
            "spend": [
                {"currency": cur, "total": f"{amt:.2f}"}
                for cur, amt in sorted(month_totals.items())
            ],
            "txn_count": month_count,
        })

    # ── Recent transactions (newest-first, capped) ───────────────
    merchant_txns.sort(key=lambda t: (t.txn_date or "", t.txn_id), reverse=True)
    recent = merchant_txns[offset:offset + txn_limit]
    recent_out = [
        {
            "txn_id": t.txn_id,
            "txn_date": t.txn_date,
            "currency": t.currency,
            "total": t.total,
            "project_slug": t.project_slug,
            "item_count": len(t.items or ()),
            "audit_flags": list(getattr(t, "audit_flags", []) or []),
        }
        for t in recent
    ]

    return {
        "merchant_slug": merchant.merchant_slug,
        "merchant": {
            "canonical_name": merchant.canonical_name,
            "aliases": list(merchant.aliases),
            "country": merchant.country,
            "default_category": merchant.default_category,
            "default_project": merchant.default_project,
            "extraction_hints": merchant.extraction_hints,
            "tax_id": merchant.tax_id,
            "notes": merchant.notes,
            "last_seen": merchant.last_seen,
        },
        "summary": {
            "spend": [
                {"currency": cur, "total": f"{total:.2f}"}
                for cur, total in sorted(by_currency.items())
            ],
            "txn_count": len(merchant_txns),
            "earliest_date": earliest,
            "latest_date": latest,
        },
        "convergence": {
            "auto_applied": conv["auto"],
            "corrected": conv["corrected"],
            "manual": conv["manual"],
            "unassigned": conv["unassigned"],
            "graded_slots": graded,
            "agent_touched": agent_touched,
            "accuracy": accuracy,
        },
        "by_month": series,
        "top_categories": top_categories,
        "top_projects": top_projects,
        "transactions": recent_out,
        "total_transactions": len(merchant_txns),
        "has_more_transactions": offset + len(recent) < len(merchant_txns),
    }



# ────────────────────────────────────────────────────────────────────
# Duplicate audit — retrospective sweep over the verified ledger
# (plan: tasks/plan-finance-duplicate-audit.md). The engine is pure
# (finance/duplicate_audit.py); strategy comes from the transaction-audit
# skill's audit.yaml `duplicate_audit:` block; suppressions live in the
# finance DB. Resolution (archive all but one member) is always an
# explicit owner act — nothing here runs unattended (Rule 28/30).
# ────────────────────────────────────────────────────────────────────
class DuplicateResolveBody(BaseModel):
    keep_txn_id: str


class DuplicateSuppressBody(BaseModel):
    note: str = ""


class DuplicateBatchResolveBody(BaseModel):
    # Server-side restricted to the confirmed tier — batch over weaker
    # verdicts would archive rows the evidence does not convict.
    verdict: str = "confirmed_duplicate"


def _duplicate_audit_cfg(request: Request) -> dict:
    skills = getattr(request.app.state, "skills", None)
    if skills is None:
        return {}
    try:
        full = skills.load_skill_config_file("transaction-audit", "audit.yaml") or {}
        block = full.get("duplicate_audit")
        return block if isinstance(block, dict) else {}
    except Exception:  # pragma: no cover — broken YAML degrades to engine defaults
        return {}


async def _compute_duplicate_audit(request: Request):
    """The audit plus the suppressions, reused per ledger revision: every
    page of /duplicates and every resolve used to re-run the whole audit.
    Suppressions and evidence live in the ledger database, so a change to
    either moves the revision."""
    from agntspace.finance.duplicate_audit import run_duplicate_audit

    ledger = _ledger(request)

    async def _build():
        result = await run_duplicate_audit(ledger, _duplicate_audit_cfg(request))
        suppressions = await ledger.list_duplicate_suppressions()
        return result, suppressions

    return await _revision_cached(request, ("duplicate-audit",), _build)


def _serialize_group(g, suppressed_keys: set[str]) -> dict:
    return {
        "group_id": g.group_id,
        "dup_class": g.dup_class,
        "verdict": g.verdict,
        "reason": g.reason,
        "cause": g.cause,
        "merchant_slug": g.merchant_slug,
        "currency": g.currency,
        "total": g.total,
        "surplus": g.surplus,
        "corroboration": g.corroboration,
        "items_identical": g.items_identical,
        "suggested_keep": g.suggested_keep,
        "suppressed": g.group_id in suppressed_keys,
        # What the images show, compared across members: same | different |
        # partly_same | partly_different | "" (not compared yet).
        "images": g.images,
        "members": [
            {
                "txn_id": m.txn_id,
                "txn_date": m.txn_date,
                "receipt_number": m.receipt_number,
                "document_type": m.document_type,
                "source_kind": m.source_kind,
                "source_file": m.source_file,
                "created_at": m.created_at,
                "item_count": m.item_count,
                "attachment_url": _attachment_url(m),
                "attachment_kind": _attachment_kind(m),
                # Evidence from the import's source (when it declared it).
                "entered_at": m.entered_at,
                "source_record": m.source_record,
                # Evidence from the optical read (when the image was read).
                "identity": dict(m.identity),
                "identity_read_at": m.identity_read_at,
            }
            for m in g.members
        ],
    }


@router.get("/duplicates")
async def list_duplicate_groups(
    request: Request,
    verdict: str = "",
    include_suppressed: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    """Every duplicate group over the verified ledger, strongest verdict
    first. ``total`` counts the filtered set BEFORE slicing (Rule 20)."""
    result, suppressions = await _compute_duplicate_audit(request)
    suppressed_keys = {s["group_key"] for s in suppressions}
    groups = [g for g in result.groups if include_suppressed or g.group_id not in suppressed_keys]
    if verdict:
        groups = [g for g in groups if g.verdict == verdict]
    total = len(groups)
    sliced = groups[offset : offset + max(0, limit)]
    return {
        "groups": [_serialize_group(g, suppressed_keys) for g in sliced],
        "total": total,
        "shown": len(sliced),
        "has_more": offset + len(sliced) < total,
        "tallies": result.tallies,
        "surplus_total": result.surplus_total,
        "suppressed_total": len(suppressions),
        "suppressions": [
            {
                "group_key": s["group_key"],
                "member_txn_ids": s["member_txn_ids"],
                "note": s["note"],
                "created_at": s["created_at"],
            }
            for s in suppressions
        ],
        "empty_date": {
            "txn_ids": list(result.empty_date_txn_ids),
            "total": len(result.empty_date_txn_ids),
        },
    }


def _find_group(result, group_id: str):
    for g in result.groups:
        if g.group_id == group_id:
            return g
    return None


@router.post("/duplicates/{group_id}/resolve")
async def resolve_duplicate_group(
    request: Request, group_id: str, body: DuplicateResolveBody
) -> dict:
    """Keep one member, archive the rest. Reversible (archive is soft;
    /transactions/{id}/reopen brings a row back)."""
    result, _ = await _compute_duplicate_audit(request)
    group = _find_group(result, group_id)
    if group is None:
        # The id hashes the member set, so a stale card (someone archived a
        # member meanwhile) 404s instead of archiving the wrong rows.
        raise HTTPException(status_code=404, detail=f"Duplicate group not found: {group_id}")
    member_ids = [m.txn_id for m in group.members]
    if body.keep_txn_id not in member_ids:
        raise HTTPException(
            status_code=400,
            detail=f"keep_txn_id {body.keep_txn_id} is not a member of {group_id}",
        )
    ledger = _ledger(request)
    archived: list[str] = []
    failed: list[str] = []
    for txn_id in member_ids:
        if txn_id == body.keep_txn_id:
            continue
        ok = await ledger.soft_delete_transaction(txn_id)
        if ok:
            await _mirror_archived_transaction(request, txn_id)
        (archived if ok else failed).append(txn_id)
    invalidate_finance_summary_cache(request)
    if failed:
        raise HTTPException(
            status_code=500,
            detail={
                "message": f"Archived {len(archived)} of {len(archived) + len(failed)} duplicates; "
                f"these rows refused: {', '.join(failed)}",
                "archived": archived,
                "failed": failed,
            },
        )
    return {"ok": True, "group_id": group_id, "kept": body.keep_txn_id, "archived": archived}


class DuplicateReadImagesBody(BaseModel):
    # True re-reads images already read (the owner doubts a read);
    # false reads only the members not read yet.
    force: bool = False


@router.post("/duplicates/{group_id}/read-images")
async def read_duplicate_group_images(
    request: Request, group_id: str, body: DuplicateReadImagesBody | None = None
) -> dict:
    """Queue an optical read of every document in the group (finance/
    receipt_identity.py). Each read is one vision call through the work
    queue, so a failed call is retried, never lost (Rule 10). The verdict
    changes on the next audit once the reads are stored."""
    result, _ = await _compute_duplicate_audit(request)
    group = _find_group(result, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail=f"Duplicate group not found: {group_id}")
    docs = [m for m in group.members if m.source_kind == "doc"]
    if not docs:
        raise HTTPException(
            status_code=409,
            detail="This group has no receipt images to compare: its rows were imported, "
            "not photographed.",
        )
    force = bool(body.force) if body else False
    targets = [m.txn_id for m in docs if force or not m.identity_read_at]
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        raise HTTPException(status_code=503, detail="The work queue is not running.")
    queued: list[str] = []
    for txn_id in targets:
        job_id = await work_queue.enqueue(
            "finance_identity_read", {"txn_id": txn_id, "force": force},
        )
        if job_id is not None:
            queued.append(txn_id)
    return {
        "ok": True,
        "group_id": group_id,
        "queued": queued,
        "already_read": [m.txn_id for m in docs if m.txn_id not in targets],
    }


@router.post("/duplicates/{group_id}/suppress")
async def suppress_duplicate_group(
    request: Request, group_id: str, body: DuplicateSuppressBody | None = None
) -> dict:
    """Record 'not a duplicate' — the group never surfaces again (Rule 27)."""
    result, _ = await _compute_duplicate_audit(request)
    group = _find_group(result, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail=f"Duplicate group not found: {group_id}")
    ok = await _ledger(request).add_duplicate_suppression(
        group_id, [m.txn_id for m in group.members], note=(body.note if body else "") or ""
    )
    if not ok:
        raise HTTPException(status_code=500, detail="Could not record the suppression.")
    return {"ok": True, "group_id": group_id, "suppressed": True}


@router.delete("/duplicates/{group_id}/suppress")
async def unsuppress_duplicate_group(request: Request, group_id: str) -> dict:
    """Reverse a 'not a duplicate' verdict (Rule 29 — no dead ends)."""
    ok = await _ledger(request).remove_duplicate_suppression(group_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"No suppression for: {group_id}")
    return {"ok": True, "group_id": group_id, "suppressed": False}


@router.post("/duplicates/resolve-batch")
async def resolve_duplicate_batch(
    request: Request, body: DuplicateBatchResolveBody | None = None
) -> dict:
    """Resolve every unsuppressed CONFIRMED group at once, keeping each
    group's deterministic keeper (richest read, then oldest). The UI offers
    this only with the list on screen; weaker verdicts are refused server-side."""
    verdict = (body.verdict if body else "confirmed_duplicate") or "confirmed_duplicate"
    if verdict != "confirmed_duplicate":
        raise HTTPException(
            status_code=400,
            detail="Batch resolve is limited to confirmed_duplicate — weaker verdicts "
            "need per-group review.",
        )
    result, suppressions = await _compute_duplicate_audit(request)
    suppressed_keys = {s["group_key"] for s in suppressions}
    ledger = _ledger(request)
    resolved: list[dict] = []
    failed: list[str] = []
    for g in result.groups:
        if g.verdict != verdict or g.group_id in suppressed_keys:
            continue
        archived: list[str] = []
        for m in g.members:
            if m.txn_id == g.suggested_keep:
                continue
            ok = await ledger.soft_delete_transaction(m.txn_id)
            if ok:
                await _mirror_archived_transaction(request, m.txn_id)
                archived.append(m.txn_id)
            else:
                failed.append(m.txn_id)
        resolved.append({"group_id": g.group_id, "kept": g.suggested_keep, "archived": archived})
    invalidate_finance_summary_cache(request)
    return {
        "ok": not failed,
        "resolved": resolved,
        "resolved_total": len(resolved),
        "failed": failed,
    }
