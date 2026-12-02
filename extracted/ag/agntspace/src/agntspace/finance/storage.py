"""Markdown serialization for finance records.

The SQLite ledger ([ledger.py](ledger.py)) is the queryable index; markdown
files under `agntspace-finance/` are the source of truth (Rule #1: vault
content survives the database). This module is the bridge — it serialises
``TransactionDraft`` / ``Transaction`` / ``Merchant`` to/from markdown with
YAML frontmatter, mirroring the wiki article + journal patterns.

Layout:

```
agntspace-finance/
├── pending/{draft_id}.md                  ← TransactionDraft awaiting approval
├── rejected/{draft_id}.md                 ← rejected drafts (audit trail)
├── transactions/YYYY-MM/{txn_id}.md       ← verified Transaction (canonical)
├── merchants/{merchant_slug}.md           ← canonical Merchant page
├── archived/{txn_id}.md                   ← soft-deleted transactions
├── library/YYYY-MM/{draft_id}{ext}        ← original receipt/invoice files,
│                                            attached to the transaction record
│                                            for the lifetime of the row
└── inbox/                                 ← drop-zone (raw receipts, transient)
```

Originals never linger in ``inbox/``: as soon as a draft is created the
receipt file is moved to ``library/YYYY-MM/{draft_id}{ext}`` so the vault
state matches what the user sees in the UI (an attached document, not a
detached image somewhere upstream). Hash-deduplicated re-ingests delete the
duplicate inbox copy because the original is already attached to the
existing draft.

Every write goes through ``VaultWriter`` so the contract runtime guard
(Rule #3 / threat-model §9.2) governs them. Callers must either be inside
a correlation scope with an authorized contract action, or inside a
``writer.trusted_scope("finance_storage")`` block, or a `trust_reason`
gets passed per write.

This module is pure I/O — no LLM, no contract logic. The ingest engine
([ingest.py](ingest.py)) and the FinanceLedger ([ledger.py](ledger.py))
call into here to persist the derived records.
"""

from __future__ import annotations

import logging
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from agntspace.finance.types import (
    LineItem,
    Merchant,
    PaymentStatus,
    TaxLine,
    Transaction,
    TransactionDraft,
    TransactionStatus,
    normalize_txn_type,
)
from agntspace.text.sections import replace_section, section_spans
from agntspace.vault.reader import dump_frontmatter, load_frontmatter

if TYPE_CHECKING:
    from agntspace.vault.paths import VaultPaths
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)


_TRUST_REASON = "finance_storage"


# ────────────────────────────────────────────────────────────────────
# Path helpers — finance-vault layout
# ────────────────────────────────────────────────────────────────────
def draft_path(draft_id: str) -> str:
    return f"finance/pending/{draft_id}.md"


def rejected_draft_path(draft_id: str) -> str:
    return f"finance/rejected/{draft_id}.md"


def transaction_path(txn_id: str, txn_date: str) -> str:
    """Verified transactions live under YYYY-MM/ for filesystem locality."""
    from agntspace.infra.timezone import local_today

    # The fallback stands in for a receipt date, so it is the user's local
    # calendar month — a UTC one files the record under the wrong folder
    # (and away from its attachment) around the month boundary.
    period = (txn_date or local_today())[:7]  # YYYY-MM
    return f"finance/transactions/{period}/{txn_id}.md"


def archived_transaction_path(txn_id: str) -> str:
    return f"finance/archived/{txn_id}.md"


def merchant_path(merchant_slug: str) -> str:
    return f"finance/merchants/{merchant_slug}.md"


def library_attachment_path(draft_id: str, txn_date: str, suffix: str) -> str:
    """Logical destination for an attached receipt or invoice file.

    The file lives under ``library/YYYY-MM/{draft_id}{ext}`` so an attachment
    is co-located with the transaction's markdown record (which uses the
    same period folder under ``transactions/``). The ``draft_id`` is the
    canonical id throughout the lifecycle — drafts retain their id when
    promoted to verified transactions, so the attachment never has to be
    renamed on approval.

    ``suffix`` is the original file extension including the dot
    (``".jpg"``, ``".pdf"``). Empty when unknown — caller's responsibility
    to pass the real source extension.
    """
    from agntspace.infra.timezone import local_today

    # Local calendar — must match ``transaction_path``'s fallback exactly, or
    # an attachment lands in a different month folder than its record.
    period = (txn_date or local_today())[:7]
    safe_suffix = (suffix or "").lower()
    return f"finance/library/{period}/{draft_id}{safe_suffix}"


def attach_receipt_to_library(
    paths: VaultPaths,
    *,
    source_logical_path: str,
    source_physical_path: Path | None,
    draft_id: str,
    txn_date: str,
) -> str:
    """Move the original receipt out of the inbox and into ``library/``.

    Returns the new logical path (``finance/library/YYYY-MM/{draft_id}{ext}``).
    If the move fails for any reason (source missing, permission error,
    cross-device rename), the function falls back to a copy + best-effort
    unlink, and on total failure returns the ORIGINAL ``source_logical_path``
    so the draft still records a valid pointer the photo endpoint can find.

    Idempotent: if the destination already exists with the same content
    (e.g. a retry after a partial failure left both files in place), the
    inbox copy is removed and the existing destination is reused. The
    function never raises.
    """
    if not draft_id:
        return source_logical_path

    src_logical = (source_logical_path or "").replace("\\", "/")
    if not src_logical:
        return source_logical_path

    # Resolve the source physical path — caller may have provided one
    # already (the ingest engine has the file path on hand). Otherwise
    # derive it from the logical path.
    src_physical: Path | None = source_physical_path
    if src_physical is None:
        try:
            src_physical = paths.resolve(src_logical)
        except Exception:  # pragma: no cover — defensive
            log.exception("attach_receipt: cannot resolve source %r", src_logical)
            return source_logical_path

    if not src_physical.exists() or not src_physical.is_file():
        # File already moved (perhaps by a previous attempt) or never landed.
        # If the logical path is already inside library/, treat as success.
        if src_logical.startswith("finance/library/"):
            return src_logical
        log.debug("attach_receipt: source missing %s — leaving pointer as-is", src_physical)
        return source_logical_path

    suffix = src_physical.suffix
    dest_logical = library_attachment_path(draft_id, txn_date, suffix)
    dest_physical = paths.resolve(dest_logical)

    # If the source already lives at the destination, nothing to do.
    try:
        if src_physical.resolve() == dest_physical.resolve():
            return dest_logical
    except OSError:
        # resolve() can fail on broken symlinks / permission errors;
        # fall through to the actual move attempt below.
        pass

    try:
        dest_physical.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        log.exception("attach_receipt: cannot create %s", dest_physical.parent)
        return source_logical_path

    # Idempotency: if dest already exists, prefer the existing copy and
    # remove the inbox duplicate. Receipts are content-hash deduped by the
    # ingest engine, so collisions on (draft_id, suffix) are essentially
    # impossible — but if one happens, keeping the older file matches the
    # "first sight wins" semantics of dedup.
    if dest_physical.exists():
        try:
            src_physical.unlink()
        except OSError:
            log.debug("attach_receipt: could not remove duplicate inbox copy %s", src_physical)
        return dest_logical

    try:
        shutil.move(str(src_physical), str(dest_physical))
        return dest_logical
    except (OSError, shutil.Error):
        log.exception("attach_receipt: move %s -> %s failed; trying copy+unlink",
                      src_physical, dest_physical)

    # Fallback: copy then best-effort unlink.
    try:
        shutil.copy2(str(src_physical), str(dest_physical))
    except OSError:
        log.exception("attach_receipt: copy %s -> %s failed",
                      src_physical, dest_physical)
        return source_logical_path
    try:
        src_physical.unlink()
    except OSError:
        log.debug("attach_receipt: copied to library but could not remove %s", src_physical)
    return dest_logical


def remove_inbox_duplicate(
    paths: VaultPaths,
    *,
    source_logical_path: str,
) -> bool:
    """Best-effort delete an inbox-resident file after content-hash dedup.

    Used by the ingest engine when a re-uploaded receipt matches an
    existing transaction by ``content_hash``. The original is already
    attached to the prior draft/transaction in ``library/``; the duplicate
    in ``inbox/`` would otherwise sit there forever.

    Refuses to act on paths outside ``finance/inbox/`` — paranoia against
    bad logical paths flowing in from a buggy caller. Never raises.
    """
    src_logical = (source_logical_path or "").replace("\\", "/")
    if not src_logical.startswith("finance/inbox/"):
        return False
    try:
        physical = paths.resolve(src_logical)
    except Exception:  # pragma: no cover — defensive
        log.exception("remove_inbox_duplicate: cannot resolve %r", src_logical)
        return False
    if not physical.exists():
        return False
    try:
        physical.unlink()
        return True
    except OSError:
        log.debug("remove_inbox_duplicate: could not delete %s", physical)
        return False


def remove_transaction_markdown(
    paths: VaultPaths,
    *,
    txn_id: str,
    txn_date: str,
) -> bool:
    """Delete the transaction markdown that a GIVEN date would resolve to.

    The verified-transaction path embeds ``YYYY-MM``
    (``finance/transactions/2026-08/<id>.md``), so correcting a date across a
    month boundary makes ``write_transaction`` emit a file at a NEW path while
    the old one keeps sitting there — same ``txn_id``, stale date, wrong
    month. That is not a cosmetic leftover: ``read_transaction``'s fallback
    scan matches by ``/<txn_id>.md`` and would find whichever it reached
    first, and the vault would show one purchase filed under two months.

    Call with the OLD date AFTER writing at the new one, so a crash between
    the two leaves a duplicate (recoverable) rather than nothing (not).

    Refuses to touch anything outside ``finance/transactions/`` — the same
    paranoia as ``remove_inbox_duplicate``, because this one takes a date
    that came from a user. Never raises.
    """
    if not txn_id or not txn_date:
        return False
    logical = transaction_path(txn_id, txn_date).replace("\\", "/")
    if not logical.startswith("finance/transactions/"):  # pragma: no cover — defensive
        log.warning("remove_transaction_markdown: refusing %r", logical)
        return False
    try:
        physical = paths.resolve(logical)
    except Exception:  # pragma: no cover — defensive
        log.exception("remove_transaction_markdown: cannot resolve %r", logical)
        return False
    if not physical.exists():
        return False
    try:
        physical.unlink()
        return True
    except OSError:
        log.warning("remove_transaction_markdown: could not delete %s", physical)
        return False


# ────────────────────────────────────────────────────────────────────
# YAML helpers — minimal, no PyYAML round-trip surprises
# ────────────────────────────────────────────────────────────────────
def _yaml_quote(value: str) -> str:
    """Quote a string for YAML frontmatter. Conservative: always quote.

    Receipts contain ``:``, ``#``, ``-``, leading digits — every YAML
    special. Quoting unconditionally side-steps the entire question.
    Backslash escapes inside the string; double quotes escape themselves.
    """
    if value is None:
        return '""'
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def _format_frontmatter(data: dict) -> str:
    """Format a dict as YAML frontmatter.

    Handles primitives + lists + nested dicts up to the depth needed for
    line items. Avoids PyYAML to keep zero-dep parity with the rest of
    the finance package — these documents have a known small schema.
    """
    lines: list[str] = []

    def _emit(key: str, value, indent: int) -> None:
        prefix = " " * indent
        if value is None or value == "":
            lines.append(f"{prefix}{key}: \"\"")
            return
        if isinstance(value, bool):
            lines.append(f"{prefix}{key}: {'true' if value else 'false'}")
            return
        if isinstance(value, (int, float)):
            lines.append(f"{prefix}{key}: {value}")
            return
        if isinstance(value, str):
            lines.append(f"{prefix}{key}: {_yaml_quote(value)}")
            return
        if isinstance(value, list):
            if not value:
                lines.append(f"{prefix}{key}: []")
                return
            lines.append(f"{prefix}{key}:")
            for entry in value:
                if isinstance(entry, dict):
                    first = True
                    for sub_k, sub_v in entry.items():
                        if first:
                            lines.append(f"{prefix}  - {sub_k}: {_yaml_format_scalar(sub_v)}")
                            first = False
                        else:
                            _emit(sub_k, sub_v, indent + 4)
                else:
                    lines.append(f"{prefix}  - {_yaml_format_scalar(entry)}")
            return
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            for sub_k, sub_v in value.items():
                _emit(sub_k, sub_v, indent + 2)
            return
        # Fallback: stringify
        lines.append(f"{prefix}{key}: {_yaml_quote(str(value))}")

    for k, v in data.items():
        _emit(k, v, 0)
    return "\n".join(lines)


def _yaml_format_scalar(value) -> str:
    if value is None:
        return '""'
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return _yaml_quote(str(value))


def _build_document(metadata: dict, body: str) -> str:
    """Assemble frontmatter + body into a single markdown document."""
    fm = _format_frontmatter(metadata)
    return f"---\n{fm}\n---\n\n{body.rstrip()}\n"


# ────────────────────────────────────────────────────────────────────
# TransactionDraft serialization
# ────────────────────────────────────────────────────────────────────
def write_draft(writer: VaultWriter, draft: TransactionDraft) -> str:
    """Persist a draft to ``pending/`` and return the logical path written."""
    path = draft_path(draft.draft_id)
    metadata = _draft_to_frontmatter(draft)
    body = _draft_body(draft)
    writer.write(path, _build_document(metadata, body), versioned=False, trust_reason=_TRUST_REASON)
    return path


def read_draft(reader: VaultReader, draft_id: str) -> TransactionDraft | None:
    """Load a draft by ID, or None if not found."""
    try:
        doc = reader.read(draft_path(draft_id))
    except FileNotFoundError:
        return None
    if doc is None or not doc.metadata:
        return None
    return _frontmatter_to_draft(doc.metadata)


def list_drafts(reader: VaultReader) -> list[str]:
    """Return draft IDs currently pending. Newest-first by mtime if available.

    ``VaultReader.list_files`` returns ``list[Path]``; this helper accepts
    both ``Path`` and ``str`` items defensively so a stub reader returning
    strings (legacy test fixtures) keeps working alongside the production
    reader. Coerces to string + filename-only before stripping the ``.md``
    suffix, which yields the draft_id.
    """
    raw = reader.list_files("finance/pending") if hasattr(reader, "list_files") else []
    ids: list[str] = []
    for entry in raw:
        # Path → just the filename; str → split on either separator
        if hasattr(entry, "name") and hasattr(entry, "suffix"):
            if entry.suffix != ".md":
                continue
            ids.append(entry.stem)
        else:
            s = str(entry)
            if not s.endswith(".md"):
                continue
            # Handle both POSIX and Windows separators
            base = s.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
            ids.append(base.removesuffix(".md"))
    return sorted(ids)


def archive_rejected_draft(
    writer: VaultWriter,
    draft: TransactionDraft,
    reason: str = "",
) -> str:
    """Move a draft from ``pending/`` to ``rejected/`` with the user's reason.

    The original ``pending/`` file is left in place by this function — the
    caller (typically the API approve/reject route) owns the deletion or
    moves to a separate archive path. Keeping it idempotent here means the
    ledger state and the markdown state can be reconciled even if the API
    call is retried.
    """
    metadata = _draft_to_frontmatter(draft)
    metadata["rejected_reason"] = reason
    metadata["rejected_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    body = _draft_body(draft, rejected_reason=reason)
    path = rejected_draft_path(draft.draft_id)
    writer.write(path, _build_document(metadata, body), versioned=False, trust_reason=_TRUST_REASON)
    return path


def remove_pending_draft(paths: VaultPaths, draft_id: str) -> bool:
    """Delete the ``pending/`` markdown once its draft is settled.

    The pending file is the draft's WORKING copy. When the ledger row moves
    to verified / rejected / archived, the canonical record lives elsewhere
    (the row itself, the ``transactions/`` mirror, the ``rejected/`` audit
    copy) and a leftover here reads as still-awaiting-review. Until
    2026-08-14 nothing ever removed these — 238 of the live vault's 245
    ``pending/`` files were settled leftovers or duplicates.

    Resolution goes through ``VaultPaths.resolve`` (path-confined). Missing
    file is a no-op ``False`` so callers stay idempotent; failures log and
    return ``False`` — a leftover file is clutter, never worth failing an
    approval over.
    """
    try:
        p = paths.resolve(draft_path(draft_id))
    except Exception:  # noqa: BLE001 — resolution failure degrades to "not removed"
        log.warning("remove_pending_draft: resolve failed for %s", draft_id, exc_info=True)
        return False
    try:
        if p.is_file():
            p.unlink()
            return True
    except OSError:
        log.warning("remove_pending_draft: unlink failed for %s", draft_id, exc_info=True)
    return False


def draft_from_transaction(txn: Transaction) -> TransactionDraft:
    """Reconstruct a ``TransactionDraft`` from a ledger ``Transaction`` row.

    Reverse of the draft → row mapping. Used when the pending markdown is
    missing or needs re-materialising (the reopen route re-creates the
    working copy this way, keeping the invariant "status=draft ⟺ a
    ``pending/`` file exists"). ``merchant_raw`` is not persisted on the
    ledger row, so it is seeded empty — the user's edit supplies it.
    ``extracted_at`` is left empty (not stored on the row); informational
    only. Single copy — ``ReceiptIngest._txn_to_draft`` delegates here.
    """
    return TransactionDraft(
        draft_id=txn.txn_id,
        txn_date=txn.txn_date,
        merchant_slug=txn.merchant_slug,
        merchant_raw="",
        currency=txn.currency,
        total=txn.total,
        tax=txn.tax,
        project_slug=txn.project_slug,
        items=txn.items,
        payment_method=txn.payment_method,
        source_file=txn.source_file,
        content_hash=txn.content_hash,
        correlation_id=txn.correlation_id,
        notes=txn.notes,
        receipt_number=txn.receipt_number,
        document_type=txn.document_type,
        subtotal=txn.subtotal,
        vendor_tax_id=txn.vendor_tax_id,
        vendor_address=txn.vendor_address,
        due_date=txn.due_date,
        discount_total=txn.discount_total,
        discount_description=txn.discount_description,
        tip=txn.tip,
        rounding=txn.rounding,
        tax_breakdown=txn.tax_breakdown,
        buyer_tax_id=txn.buyer_tax_id,
        reverse_charge=txn.reverse_charge,
        audit_flags=txn.audit_flags,
        extraction_model=txn.extraction_model,
    )


def _draft_to_frontmatter(draft: TransactionDraft) -> dict:
    return {
        "draft_id": draft.draft_id,
        "txn_date": draft.txn_date,
        "merchant_slug": draft.merchant_slug,
        "merchant_raw": draft.merchant_raw,
        "currency": draft.currency,
        "total": draft.total,
        "tax": draft.tax,
        "project_slug": draft.project_slug,
        "payment_method": draft.payment_method,
        "source_file": draft.source_file,
        "content_hash": draft.content_hash,
        "correlation_id": draft.correlation_id,
        "audit_flags": list(draft.audit_flags),
        "extracted_at": draft.extracted_at,
        "items": [_item_to_dict(item) for item in draft.items],
        "notes": draft.notes,
        # Phase 1.5 accounting fields
        "receipt_number": draft.receipt_number,
        "document_type": draft.document_type,
        "subtotal": draft.subtotal,
        "vendor_tax_id": draft.vendor_tax_id,
        "vendor_address": draft.vendor_address,
        "due_date": draft.due_date,
        "discount_total": draft.discount_total,
        "discount_description": draft.discount_description,
        "tip": draft.tip,
        "rounding": draft.rounding,
        # Phase 1.5 — VAT
        "tax_breakdown": [_taxline_to_dict(tl) for tl in draft.tax_breakdown],
        "buyer_tax_id": draft.buyer_tax_id,
        "reverse_charge": draft.reverse_charge,
        # Phase 2.2 — settlement state. Written even when unknown so the shape
        # is stable and a hand-edit has an obvious slot to fill in.
        "payment_status": draft.payment_status.value,
        "payment_status_source": draft.payment_status_source,
        "paid_date": draft.paid_date,
        "paid_amount": draft.paid_amount,
        "reconciled": draft.reconciled,
        "reconciled_date": draft.reconciled_date,
        "reimbursable": draft.reimbursable,
        "reimbursed": draft.reimbursed,
        "tags": list(draft.tags),
        # Money-flow direction (2026-08-04)
        "txn_type": draft.txn_type,
        "extraction_model": draft.extraction_model,
        "kind": "transaction_draft",
    }


def _draft_body(draft: TransactionDraft, *, rejected_reason: str = "") -> str:
    lines = [f"# Pending transaction — {draft.merchant_raw or draft.merchant_slug or 'unknown'} — {draft.txn_date}"]
    lines.append("")
    lines.append("Drafted by bookkeeper. Awaiting your review.")
    if draft.audit_flags:
        lines.append("")
        lines.append("## Audit flags")
        for flag in draft.audit_flags:
            lines.append(f"- {flag}")
    if rejected_reason:
        lines.append("")
        lines.append("## Rejection reason")
        lines.append(rejected_reason)
    return "\n".join(lines)


def _frontmatter_to_draft(meta: dict) -> TransactionDraft:
    return TransactionDraft(
        draft_id=str(meta.get("draft_id", "")),
        txn_date=str(meta.get("txn_date", "")),
        merchant_slug=str(meta.get("merchant_slug", "")),
        merchant_raw=str(meta.get("merchant_raw", "")),
        currency=str(meta.get("currency", "")),
        total=str(meta.get("total", "0.00")),
        tax=str(meta.get("tax", "0.00")),
        project_slug=str(meta.get("project_slug", "")),
        items=tuple(_dict_to_item(d) for d in (meta.get("items") or [])),
        payment_method=str(meta.get("payment_method", "")),
        source_file=str(meta.get("source_file", "")),
        content_hash=str(meta.get("content_hash", "")),
        correlation_id=str(meta.get("correlation_id", "")),
        notes=str(meta.get("notes", "")),
        audit_flags=tuple(meta.get("audit_flags") or ()),
        extracted_at=str(meta.get("extracted_at", "")),
        receipt_number=str(meta.get("receipt_number", "")),
        document_type=str(meta.get("document_type", "")),
        subtotal=str(meta.get("subtotal", "")),
        vendor_tax_id=str(meta.get("vendor_tax_id", "")),
        vendor_address=str(meta.get("vendor_address", "")),
        due_date=str(meta.get("due_date", "")),
        discount_total=str(meta.get("discount_total", "")),
        discount_description=str(meta.get("discount_description", "")),
        tip=str(meta.get("tip", "")),
        rounding=str(meta.get("rounding", "")),
        tax_breakdown=tuple(
            _dict_to_taxline(d) for d in (meta.get("tax_breakdown") or [])
        ),
        buyer_tax_id=str(meta.get("buyer_tax_id", "")),
        reverse_charge=bool(meta.get("reverse_charge", False)),
        payment_status=_read_payment_status(meta.get("payment_status")),
        payment_status_source=str(meta.get("payment_status_source", "")),
        paid_date=str(meta.get("paid_date", "")),
        paid_amount=str(meta.get("paid_amount", "")),
        reconciled=bool(meta.get("reconciled", False)),
        reconciled_date=str(meta.get("reconciled_date", "")),
        reimbursable=bool(meta.get("reimbursable", False)),
        reimbursed=bool(meta.get("reimbursed", False)),
        tags=tuple(str(t) for t in (meta.get("tags") or ()) if str(t).strip()),
        txn_type=normalize_txn_type(str(meta.get("txn_type", "")) or None),
        extraction_model=str(meta.get("extraction_model", "") or ""),
    )


def _read_payment_status(value: object) -> PaymentStatus:
    """Frontmatter value → ``PaymentStatus``, never raising.

    A hand-edited file is the expected source of a bad value here, so an
    unrecognised one degrades to UNKNOWN rather than making the whole record
    unreadable — and UNKNOWN is the one answer that can't misstate the user's
    money.
    """
    try:
        return PaymentStatus(str(value or ""))
    except ValueError:
        log.debug("unrecognised payment_status %r in frontmatter", value)
        return PaymentStatus.UNKNOWN


# ────────────────────────────────────────────────────────────────────
# Transaction (verified) serialization
# ────────────────────────────────────────────────────────────────────
def write_transaction(writer: VaultWriter, txn: Transaction) -> str:
    """Persist a verified transaction. Path includes YYYY-MM for locality."""
    path = transaction_path(txn.txn_id, txn.txn_date)
    metadata = _txn_to_frontmatter(txn)
    body = _txn_body(txn)
    writer.write(path, _build_document(metadata, body), versioned=True, trust_reason=_TRUST_REASON)
    return path


def archive_transaction_markdown(
    writer: VaultWriter,
    paths: VaultPaths | None,
    txn: Transaction,
) -> str:
    """Move the on-disk mirror of a soft-deleted transaction to ``archived/``.

    SQL is the source of truth; the markdown is its materialized export — a
    file in ``transactions/`` still claiming ``verified`` after the DB
    flipped to ``archived`` is a lie to every file-based reader (Obsidian,
    grep, backups). Call AFTER ``soft_delete_transaction`` with the re-read
    row, so the frontmatter serializes the real (archived) status.

    Write-then-remove: a crash between the two leaves a duplicate
    (recoverable) rather than nothing. When ``paths`` is unavailable the old
    file survives as that same recoverable duplicate. Never raises past the
    remove — the writer's failure is the caller's to log.
    """
    path = archived_transaction_path(txn.txn_id)
    metadata = _txn_to_frontmatter(txn)
    body = _txn_body(txn)
    writer.write(path, _build_document(metadata, body), versioned=True, trust_reason=_TRUST_REASON)
    if paths is not None:
        remove_transaction_markdown(paths, txn_id=txn.txn_id, txn_date=txn.txn_date)
    return path


def remove_archived_markdown(paths: VaultPaths, txn_id: str) -> bool:
    """Delete ``archived/<txn_id>.md`` — the inverse mirror move, for reopen.

    Same confinement paranoia as ``remove_transaction_markdown``: refuses
    anything that does not resolve under ``finance/archived/``. Never raises.
    """
    if not txn_id:
        return False
    logical = archived_transaction_path(txn_id).replace("\\", "/")
    if not logical.startswith("finance/archived/"):  # pragma: no cover — defensive
        log.warning("remove_archived_markdown: refusing %r", logical)
        return False
    try:
        physical = paths.resolve(logical)
    except Exception:  # pragma: no cover — defensive
        log.exception("remove_archived_markdown: cannot resolve %r", logical)
        return False
    if not physical.exists():
        return False
    try:
        physical.unlink()
        return True
    except OSError:
        log.warning("remove_archived_markdown: could not delete %s", physical)
        return False


def read_transaction(
    reader: VaultReader,
    txn_id: str,
    txn_date: str = "",
) -> Transaction | None:
    """Load a transaction by id. Provide ``txn_date`` (or any YYYY-MM-DD) if
    known; we use it to locate the file directly. Otherwise we scan recent
    months — slow on huge ledgers, fine for personal use."""
    if txn_date:
        try:
            doc = reader.read(transaction_path(txn_id, txn_date))
        except FileNotFoundError:
            doc = None
        if doc and doc.metadata:
            return _frontmatter_to_txn(doc.metadata)
    # Fall back to scanning if reader supports listing
    if hasattr(reader, "list_files"):
        for p in reader.list_files("finance/transactions"):
            if p.endswith(f"/{txn_id}.md"):
                try:
                    doc = reader.read(p)
                except FileNotFoundError:
                    continue
                if doc and doc.metadata:
                    return _frontmatter_to_txn(doc.metadata)
    return None


def _txn_to_frontmatter(txn: Transaction) -> dict:
    return {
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
        "items": [_item_to_dict(item) for item in txn.items],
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
        # Phase 1.5 — VAT
        "tax_breakdown": [_taxline_to_dict(tl) for tl in txn.tax_breakdown],
        "buyer_tax_id": txn.buyer_tax_id,
        "reverse_charge": txn.reverse_charge,
        # Phase 2.2 — settlement state (see PaymentStatus). No `overdue` key:
        # it is derived from due_date at read time, and a stored one would be
        # wrong the day after the file was written.
        "payment_status": txn.payment_status.value,
        "payment_status_source": txn.payment_status_source,
        "paid_date": txn.paid_date,
        "paid_amount": txn.paid_amount,
        "reconciled": txn.reconciled,
        "reconciled_date": txn.reconciled_date,
        "reimbursable": txn.reimbursable,
        "reimbursed": txn.reimbursed,
        "tags": list(txn.tags),
        # Money-flow direction (2026-08-04)
        "txn_type": txn.txn_type,
        "extraction_model": txn.extraction_model,
        "kind": "transaction",
    }


def _txn_body(txn: Transaction) -> str:
    parts = [
        f"# {txn.merchant_slug or 'Transaction'} — {txn.txn_date} — {txn.total} {txn.currency}",
        "",
        f"Verified transaction. Status: **{txn.status.value}**.",
    ]
    if txn.items:
        parts.append("")
        parts.append("## Line items")
        for item in txn.items:
            descr = item.description or "(no description)"
            cat = item.category_slug or "uncategorised"
            proj = f", project: {item.project_slug}" if item.project_slug else ""
            parts.append(f"- {descr} — {item.amount} {txn.currency} ({cat}{proj})")
    return "\n".join(parts)


def _frontmatter_to_txn(meta: dict) -> Transaction:
    try:
        status = TransactionStatus(str(meta.get("status", "verified")))
    except ValueError:
        status = TransactionStatus.VERIFIED
    return Transaction(
        txn_id=str(meta.get("txn_id", "")),
        txn_date=str(meta.get("txn_date", "")),
        merchant_slug=str(meta.get("merchant_slug", "")),
        currency=str(meta.get("currency", "")),
        total=str(meta.get("total", "0.00")),
        tax=str(meta.get("tax", "0.00")),
        project_slug=str(meta.get("project_slug", "")),
        status=status,
        items=tuple(_dict_to_item(d) for d in (meta.get("items") or [])),
        payment_method=str(meta.get("payment_method", "")),
        source_file=str(meta.get("source_file", "")),
        content_hash=str(meta.get("content_hash", "")),
        correlation_id=str(meta.get("correlation_id", "")),
        notes=str(meta.get("notes", "")),
        created_at=str(meta.get("created_at", "")),
        verified_at=str(meta.get("verified_at", "")),
        receipt_number=str(meta.get("receipt_number", "")),
        document_type=str(meta.get("document_type", "")),
        subtotal=str(meta.get("subtotal", "")),
        vendor_tax_id=str(meta.get("vendor_tax_id", "")),
        vendor_address=str(meta.get("vendor_address", "")),
        due_date=str(meta.get("due_date", "")),
        discount_total=str(meta.get("discount_total", "")),
        discount_description=str(meta.get("discount_description", "")),
        tip=str(meta.get("tip", "")),
        rounding=str(meta.get("rounding", "")),
        tax_breakdown=tuple(
            _dict_to_taxline(d) for d in (meta.get("tax_breakdown") or [])
        ),
        buyer_tax_id=str(meta.get("buyer_tax_id", "")),
        reverse_charge=bool(meta.get("reverse_charge", False)),
        payment_status=_read_payment_status(meta.get("payment_status")),
        payment_status_source=str(meta.get("payment_status_source", "")),
        paid_date=str(meta.get("paid_date", "")),
        paid_amount=str(meta.get("paid_amount", "")),
        reconciled=bool(meta.get("reconciled", False)),
        reconciled_date=str(meta.get("reconciled_date", "")),
        reimbursable=bool(meta.get("reimbursable", False)),
        reimbursed=bool(meta.get("reimbursed", False)),
        tags=tuple(str(t) for t in (meta.get("tags") or ()) if str(t).strip()),
        txn_type=normalize_txn_type(str(meta.get("txn_type", "")) or None),
        extraction_model=str(meta.get("extraction_model", "") or ""),
    )


# ────────────────────────────────────────────────────────────────────
# Merchant page serialization
# ────────────────────────────────────────────────────────────────────
def write_merchant(writer: VaultWriter, merchant: Merchant) -> str:
    path = merchant_path(merchant.merchant_slug)
    metadata = {
        "merchant_slug": merchant.merchant_slug,
        "canonical_name": merchant.canonical_name,
        "country": merchant.country,
        "default_category": merchant.default_category,
        "last_seen": merchant.last_seen,
        "aliases": list(merchant.aliases),
        "notes": merchant.notes,
        "kind": "merchant",
    }
    body_lines = [
        f"# {merchant.canonical_name}",
        "",
        f"Default category: **{merchant.default_category or 'unset'}**.",
    ]
    if merchant.aliases:
        body_lines.append("")
        body_lines.append("## Aliases")
        for alias in merchant.aliases:
            body_lines.append(f"- {alias}")
    body = "\n".join(body_lines)
    writer.write(path, _build_document(metadata, body), versioned=False, trust_reason=_TRUST_REASON)
    return path


def read_merchant(reader: VaultReader, merchant_slug: str) -> Merchant | None:
    try:
        doc = reader.read(merchant_path(merchant_slug))
    except FileNotFoundError:
        return None
    if doc is None or not doc.metadata:
        return None
    meta = doc.metadata
    return Merchant(
        merchant_slug=str(meta.get("merchant_slug", "")),
        canonical_name=str(meta.get("canonical_name", "")),
        aliases=tuple(meta.get("aliases") or ()),
        country=str(meta.get("country", "")),
        default_category=str(meta.get("default_category", "")),
        notes=str(meta.get("notes", "")),
        last_seen=str(meta.get("last_seen", "")),
    )


# ────────────────────────────────────────────────────────────────────
# LineItem helpers
# ────────────────────────────────────────────────────────────────────
def _item_to_dict(item: LineItem) -> dict:
    return {
        "item_id": item.item_id,
        "description": item.description,
        "quantity": item.quantity,
        "unit_price": item.unit_price,
        "amount": item.amount,
        "category_slug": item.category_slug,
        "project_slug": item.project_slug,
        "tax_deductible": item.tax_deductible,
        "notes": item.notes,
        "item_code": item.item_code,
        "discount": item.discount,
        "tax_rate": item.tax_rate,
        "annotation": item.annotation,
        "annotation_note": item.annotation_note,
        "annotation_resolution": item.annotation_resolution,
    }


def _dict_to_item(d: dict) -> LineItem:
    return LineItem(
        item_id=str(d.get("item_id", "")),
        description=str(d.get("description", "")),
        quantity=str(d.get("quantity", "")),
        unit_price=str(d.get("unit_price", "")),
        amount=str(d.get("amount", "0.00")),
        category_slug=str(d.get("category_slug", "")),
        project_slug=str(d.get("project_slug", "")),
        tax_deductible=bool(d.get("tax_deductible", False)),
        notes=str(d.get("notes", "")),
        item_code=str(d.get("item_code", "")),
        discount=str(d.get("discount", "")),
        tax_rate=str(d.get("tax_rate", "")),
        annotation=str(d.get("annotation", "")),
        annotation_note=str(d.get("annotation_note", "")),
        annotation_resolution=str(d.get("annotation_resolution", "")),
    )


def _taxline_to_dict(tl: TaxLine) -> dict:
    return {
        "rate": tl.rate,
        "amount": tl.amount,
        "taxable_base": tl.taxable_base,
    }


def project_mirror_paths(txn_id: str, txn_date: str = "") -> list[str]:
    """Every markdown path a transaction might occupy.

    Status decides which one is live. A merge checks all of them and
    patches the files that exist, so a draft, a verified row, a rejection,
    and an archive stay in agreement with the ledger.
    """
    paths = [
        draft_path(txn_id),
        rejected_draft_path(txn_id),
        archived_transaction_path(txn_id),
    ]
    if txn_date:
        paths.insert(0, transaction_path(txn_id, txn_date))
    return paths


def retag_project_in_document(content: str, old_slug: str, new_slug: str) -> str | None:
    """Rewrite project slugs in one finance document. None when nothing matched.

    Only ``project_slug``, each line item's ``project_slug``, and
    ``default_project``. When a line item moves, the generated
    ``## Line items`` list is rebuilt from those items. Notes and any
    other prose that mention the old name stay — that text is a record
    of what was written, not the join key.
    """
    if not old_slug or old_slug == new_slug:
        return None
    metadata, body = load_frontmatter(content)
    changed = False
    if metadata.get("project_slug") == old_slug:
        metadata["project_slug"] = new_slug
        changed = True
    if metadata.get("default_project") == old_slug:
        metadata["default_project"] = new_slug
        changed = True
    items = metadata.get("items")
    items_changed = False
    if isinstance(items, list):
        rewritten: list = []
        for item in items:
            if isinstance(item, dict) and item.get("project_slug") == old_slug:
                item = dict(item)
                item["project_slug"] = new_slug
                changed = True
                items_changed = True
            rewritten.append(item)
        metadata["items"] = rewritten
    if not changed:
        return None
    if items_changed and section_spans(body, "Line items"):
        # The bullet list is generated from the items. Rebuild it from the
        # rewritten items so the visible mirror matches the frontmatter.
        # Notes and any other prose are left as written.
        body = replace_section(
            body, "Line items",
            _rendered_line_items(metadata["items"], str(metadata.get("currency") or "")),
        )
    return dump_frontmatter(metadata, body)


def _rendered_line_items(items: list, currency: str) -> str:
    """The ``## Line items`` body ``write_transaction`` emits."""
    lines: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        descr = str(item.get("description") or "(no description)")
        cat = str(item.get("category_slug") or "uncategorised")
        amount = str(item.get("amount") or "0.00")
        project = str(item.get("project_slug") or "")
        project_bit = f", project: {project}" if project else ""
        lines.append(f"- {descr} — {amount} {currency} ({cat}{project_bit})")
    return "\n".join(lines)


def rewrite_project_mirrors(
    reader: VaultReader,
    writer: VaultWriter,
    *,
    txn_dates: dict[str, str],
    merchant_slugs: list[str],
    old_slug: str,
    new_slug: str,
) -> dict[str, int]:
    """Patch the finance markdown that still names ``old_slug``.

    Does not create a file. The ledger row is the source of truth; a
    missing mirror stays missing. A file that fails to rewrite is counted
    in ``failed`` and does not raise — the ledger move already happened,
    and a retry patches whatever still names the old slug.
    """
    updated = 0
    failed = 0

    def _patch(logical: str) -> None:
        nonlocal updated, failed
        if not reader.exists(logical):
            return
        try:
            doc = reader.read(logical)
            rewritten = retag_project_in_document(doc.raw, old_slug, new_slug)
            if rewritten is None:
                return
            writer.write(
                logical, rewritten, versioned=False, trust_reason=_TRUST_REASON,
            )
            updated += 1
        except Exception:
            failed += 1
            log.exception("project merge: markdown mirror not updated: %s", logical)

    for txn_id, txn_date in txn_dates.items():
        for logical in project_mirror_paths(txn_id, txn_date):
            _patch(logical)
    for slug in merchant_slugs:
        _patch(merchant_path(slug))
    return {"updated": updated, "failed": failed}


def _dict_to_taxline(d: dict) -> TaxLine:
    if not isinstance(d, dict):
        return TaxLine(rate="", amount="", taxable_base="")
    return TaxLine(
        rate=str(d.get("rate", "")),
        amount=str(d.get("amount", "")),
        taxable_base=str(d.get("taxable_base", "")),
    )


__all__ = [
    "draft_path",
    "rejected_draft_path",
    "transaction_path",
    "archive_transaction_markdown",
    "archived_transaction_path",
    "remove_archived_markdown",
    "merchant_path",
    "write_draft",
    "read_draft",
    "list_drafts",
    "archive_rejected_draft",
    "remove_pending_draft",
    "draft_from_transaction",
    "write_transaction",
    "read_transaction",
    "write_merchant",
    "read_merchant",
    "project_mirror_paths",
    "retag_project_in_document",
    "rewrite_project_mirrors",
]
