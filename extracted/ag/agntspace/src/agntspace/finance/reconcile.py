"""Boot-time reconciliation: recover pending drafts orphaned by silent DB failures.

Closes the silent-failure class identified 2026-04-29 (BAUHAUS receipt — Telegram
photo intercept wrote markdown to ``agntspace-finance/pending/`` and moved the
original to ``library/`` BUT every database write failed with ``OperationalError:
database is locked`` because the KB compile pipeline was holding the lock for
longer than the 5s ``busy_timeout``).

The receipt pipeline catches DB errors and logs them, then continues — by design,
because the user already saw a successful Telegram bot reply and the markdown is
intact on disk. The cost is that ``/api/finance/pending`` reads from the ledger,
so a draft with no ledger row is invisible.

This module is the safety net: at every boot, scan ``finance/pending/*.md`` and
upsert any draft whose ``draft_id`` has no row in ``finance_transactions``. The
ledger's ``commit_transaction`` is itself idempotent on ``content_hash``, so
running this against a fully-reconciled vault is a no-op. Bounded by
``max_drafts`` so a pathological backlog can't block boot.

Architectural notes:

- **Pure function-with-deps** — accepts ``VaultReader``, ``FinanceLedger``, and
  optional ``MerchantResolver`` / ``ActivityLogger``. Stub-friendly. The
  caller (main.py lifespan) owns wiring.
- **Never raises** — failure to read a single draft logs + skips; failure to
  insert a single row logs + counts as ``skipped`` and moves on. A vault
  with one corrupt frontmatter doesn't block reconciliation of the others.
- **Idempotent at every layer** — ``commit_transaction`` dedups on
  content_hash; this module skips drafts already in the ledger before even
  attempting the write. Re-running is cheap.
- **A dedup no-op is NOT a recovery (2026-08-13, Rule 20).** ``commit_transaction``
  returns the EXISTING txn_id when the draft's content_hash is already in the
  ledger under a different id — nothing was written. Counting that as
  ``recovered`` made every boot re-"recover" the same stale drafts forever and
  log a high-importance event each time (measured live: 61 such drafts,
  207 identical high events in one week — the finance spam that drowned the
  proactive-outreach heads-up). Dedup no-ops are counted as ``deduped``,
  fire no per-draft event, and a deduped-only pass logs at *low* importance.
- **Honest activity event** — emits ``finance/draft_reconciled`` per recovered
  row at *medium* importance so Rule #13 sees the agent's world model
  catching up. Aggregate ``finance/reconcile_pass_completed`` at the end:
  *high* only when a row was genuinely inserted, *medium* on failures,
  *low* when only dedup no-ops happened.
"""

from __future__ import annotations

import hashlib
import logging
from bisect import bisect_right
from itertools import islice
from typing import Any

from agntspace.finance.storage import (
    archive_rejected_draft,
    draft_path,
    list_drafts,
    read_draft,
    rejected_draft_path,
    remove_pending_draft,
)
from agntspace.finance.types import Transaction, TransactionDraft, TransactionStatus

log = logging.getLogger(__name__)


_MAX_DRAFTS_DEFAULT = 200


# Statuses whose pending/ working copy is a leftover: the record is settled
# and canonical elsewhere (the row, transactions/ mirror, rejected/ copy).
# DRAFT is deliberately absent — a true pending draft's file belongs there.
_SETTLED_STATUSES = frozenset(
    {
        TransactionStatus.VERIFIED,
        TransactionStatus.REJECTED,
        TransactionStatus.SUPERSEDED,
        TransactionStatus.ARCHIVED,
    }
)


def _draft_revision(reader: Any, draft_id: str, duplicate_of: str) -> str:
    """Bind the reviewed duplicate to the pending document and the retained row."""
    doc = reader.read(draft_path(draft_id))
    if not doc.metadata or "_frontmatter_error" in doc.metadata:
        return ""
    return hashlib.sha256(f"{draft_id}\0{duplicate_of}\0{doc.raw}".encode()).hexdigest()


async def _private_draft(ledger: Any, draft_id: str, draft: TransactionDraft | None = None) -> bool:
    """Check the pending name before reading, then the source and hash of orphan drafts."""
    if getattr(ledger, "privacy_withheld", False) is True:
        return True
    if getattr(ledger, "privacy_filtered", False) is not True:
        return False
    if await ledger.private_receipt(draft_path(draft_id), txn_id=draft_id):
        return True
    return draft is not None and await ledger.private_receipt(
        draft.source_file, draft.content_hash, txn_id=draft_id, date=draft.txn_date,
    )


async def archive_reconciled_duplicate(
    *, reader: Any, ledger: Any, writer: Any, paths: Any,
    draft_id: str, duplicate_of: str, revision: str,
) -> bool:
    """Apply one owner-approved selection. Never called by the recovery sweep.

    Verify the pair again without committing a transaction. A changed candidate,
    an existing audit copy or a missing original must leave the pending file alone.
    """
    if not revision or not duplicate_of or await _private_draft(ledger, draft_id):
        return False
    if draft_id not in list_drafts(reader):
        return False
    if (getattr(ledger, "privacy_filtered", False) is True
            and await ledger.private_receipt(rejected_draft_path(draft_id))):
        return False
    if await ledger.get_transaction(draft_id) is not None:
        return False
    retained = await ledger.get_transaction(duplicate_of)
    if retained is None or retained.status == TransactionStatus.ARCHIVED or not retained.content_hash:
        return False
    if paths.resolve(rejected_draft_path(draft_id)).exists():
        return False
    draft = read_draft(reader, draft_id)
    if (
        draft is None or draft.draft_id != draft_id
        or await _private_draft(ledger, draft_id, draft)
        or draft.content_hash != retained.content_hash
        or _draft_revision(reader, draft_id, duplicate_of) != revision
    ):
        return False
    archive_rejected_draft(
        writer, draft, reason=f"duplicate of {duplicate_of} (content_hash match), owner approved",
    )
    # A concurrent edit during the audit write must survive.
    return (
        _draft_revision(reader, draft_id, duplicate_of) == revision
        and remove_pending_draft(paths, draft_id)
    )


async def reconcile_pending_drafts(
    *,
    reader: Any,
    ledger: Any,
    merchants: Any | None = None,
    activity_logger: Any | None = None,
    max_drafts: int = _MAX_DRAFTS_DEFAULT,
    after_draft_id: str = "",
    writer: Any | None = None,
    paths: Any | None = None,
    cleanup: bool = True,
) -> dict[str, Any]:
    """Recover orphan drafts AND clean settled leftovers in ``pending/``.

    Two jobs, in this order per file:

    1. **Recover** (the original 2026-04-29 purpose): markdown on disk with
       no ledger row → commit at status=draft so the silent-DB-failure class
       heals itself at boot.
    2. **Clean up** (2026-08-14): ``pending/`` is the draft's WORKING copy,
       but until now nothing ever removed it when the draft settled — the
       live vault held 245 files of which 7 were truly pending (172 verified
       leftovers, 62 content-hash duplicates, 7 rejected/archived). With
       ``cleanup`` on (and ``writer`` + ``paths`` wired):
       - a file whose row is settled (verified/rejected/superseded/archived)
         is removed — counted in ``cleaned_settled``;
       - a duplicate without its own ledger row stays in pending/ for
         individual review, even when cleanup is enabled. Only an explicit
         owner request can move it to rejected/.
       True drafts and unreadable files are NEVER touched: a draft's file
       belongs there, and removing a file we could not read (or copy)
       would destroy the only version of it.

    Returns a result dict with counters: ``scanned``, ``already_in_ledger``
    (row exists — pre-check skip), ``recovered``, ``deduped`` (commit
    no-op'd on content_hash), ``failed``, ``unreadable``,
    ``cleaned_settled``, ``archived_duplicates``, plus id lists
    ``ids_recovered`` / ``ids_deduped`` / ``ids_cleaned``.

    Never raises. Per-draft failures degrade to counters + logs.
    """
    if getattr(ledger, "privacy_withheld", False) is True:
        return {"scanned": 0, "skipped": "strictly_private"}
    scanned = 0
    already_in_ledger = 0
    recovered = 0
    deduped = 0
    failed = 0
    unreadable = 0
    cleaned_settled = 0
    duplicate_candidates: list[dict[str, str]] = []
    ids_recovered: list[str] = []
    ids_deduped: list[str] = []
    ids_cleaned: list[str] = []

    do_cleanup = bool(cleanup and writer is not None and paths is not None)
    if cleanup and not do_cleanup:
        log.debug(
            "Finance reconcile: cleanup requested but writer/paths not wired — "
            "recover-only pass",
        )

    try:
        draft_ids = list_drafts(reader)
    except Exception:
        log.exception("Finance reconcile: failed to list pending drafts")
        return {
            "scanned": 0,
            "already_in_ledger": 0,
            "recovered": 0,
            "deduped": 0,
            "failed": 0,
            "unreadable": 0,
            "ids_recovered": [],
            "ids_deduped": [],
            "error": "list_drafts_failed",
        }

    # Retained duplicates can fill a whole page. A manual pass can continue
    # beyond that page without requiring approval or removing any duplicates.
    start = bisect_right(draft_ids, after_draft_id)
    last_visible = ""
    has_more = False
    for draft_id in islice(draft_ids, start, None):
        # A private name must never consume the page or become a cursor. In a
        # mixed ledger an orphan may only be identifiable by its source/hash,
        # so check it before counts, alias writes, duplicate review or cleanup.
        filtered = getattr(ledger, "privacy_filtered", False) is True
        if filtered:
            try:
                if await _private_draft(ledger, draft_id):
                    continue
                draft = read_draft(reader, draft_id)
                if await _private_draft(ledger, draft_id, draft):
                    continue
            except Exception as exc:  # noqa: BLE001 — fail closed without logging a private id or source path
                log.warning("Finance reconcile: draft visibility unavailable (%s)", type(exc).__name__)
                continue
        if scanned >= max_drafts:
            has_more = True
            break
        last_visible = draft_id
        scanned += 1
        # Cheap pre-check — skip drafts already in the ledger so a healthy
        # vault is a no-op.
        try:
            existing = await ledger.get_transaction(draft_id)
        except Exception:
            log.debug(
                "Finance reconcile: get_transaction failed for %s — assuming missing",
                draft_id,
                exc_info=True,
            )
            existing = None
        if existing is not None:
            already_in_ledger += 1
            status = getattr(existing, "status", None)
            if do_cleanup and status in _SETTLED_STATUSES:
                # Settled row, leftover working copy — the canonical record
                # lives elsewhere (row + transactions/ mirror or rejected/
                # audit copy). Remove the stray so pending/ means pending.
                if remove_pending_draft(paths, draft_id):
                    cleaned_settled += 1
                    ids_cleaned.append(draft_id)
            continue

        # Ordinary ledgers only need the markdown after the cheap pre-check.
        if not filtered:
            try:
                draft = read_draft(reader, draft_id)
            except Exception:
                log.exception("Finance reconcile: read_draft crashed for %s", draft_id)
                unreadable += 1
                continue
        if draft is None or draft.draft_id != draft_id:
            unreadable += 1
            log.warning(
                "Finance reconcile: draft %s present in list_drafts but read_draft "
                "returned no matching draft (check the file and frontmatter)",
                draft_id,
            )
            continue

        # Best-effort merchant alias re-recording — not load-bearing for the
        # ledger row; if the resolver is unwired or the alias is already
        # canonical, this is silently no-op'd.
        if merchants is not None and draft.merchant_slug and draft.merchant_raw:
            try:
                raw = draft.merchant_raw.strip()
                # No need to fail the whole reconcile on a merchant alias hiccup
                if raw:
                    await merchants.add_alias(draft.merchant_slug, raw)
            except Exception:
                log.debug(
                    "Finance reconcile: alias add failed for %s (non-fatal)",
                    draft.merchant_slug,
                    exc_info=True,
                )

        # Build the Transaction at status=draft and commit
        txn = Transaction(
            txn_id=draft.draft_id,
            txn_date=draft.txn_date,
            merchant_slug=draft.merchant_slug,
            currency=draft.currency,
            total=draft.total,
            tax=draft.tax,
            project_slug=draft.project_slug,
            status=TransactionStatus.DRAFT,
            items=draft.items,
            payment_method=draft.payment_method,
            source_file=draft.source_file,
            content_hash=draft.content_hash,
            correlation_id=draft.correlation_id,
            notes=draft.notes,
            receipt_number=draft.receipt_number,
            document_type=draft.document_type,
            subtotal=draft.subtotal,
            vendor_tax_id=draft.vendor_tax_id,
            vendor_address=draft.vendor_address,
            due_date=draft.due_date,
            discount_total=draft.discount_total,
            discount_description=draft.discount_description,
            tip=draft.tip,
            rounding=draft.rounding,
            tax_breakdown=draft.tax_breakdown,
            buyer_tax_id=draft.buyer_tax_id,
            reverse_charge=draft.reverse_charge,
            audit_flags=draft.audit_flags,
        )
        try:
            committed_id = await ledger.commit_transaction(txn)
            if committed_id and committed_id != draft.draft_id:
                # Content-hash dedup: this receipt's content already lives in
                # the ledger under another txn_id. Nothing was written — the
                # pending markdown is a stale duplicate, NOT an orphan. It
                # will "recover" identically on every future pass, so it must
                # not count as recovered or fire a per-draft event (Rule 20:
                # a no-op reported as work is a number that lies).
                deduped += 1
                ids_deduped.append(draft.draft_id)
                log.debug(
                    "Finance reconcile: draft %s deduped onto existing txn %s "
                    "(content_hash match, no write)",
                    draft.draft_id,
                    committed_id,
                )
                try:
                    revision = _draft_revision(reader, draft_id, committed_id)
                except (OSError, ValueError):
                    unreadable += 1
                    log.warning("Could not read the duplicate revision for %s", draft_id, exc_info=True)
                    continue
                if revision:
                    duplicate_candidates.append({
                        "draft_id": draft_id, "duplicate_of": committed_id, "revision": revision,
                    })
                continue
            recovered += 1
            ids_recovered.append(draft.draft_id)
            log.info(
                "Finance reconcile: recovered draft %s (%s %s %s)",
                draft.draft_id,
                draft.merchant_raw or draft.merchant_slug or "?",
                draft.total,
                draft.currency,
            )
            if activity_logger is not None:
                try:
                    activity_logger.log(
                        category="finance",
                        action="draft_reconciled",
                        summary=(
                            f"Recovered orphan draft {draft.draft_id} "
                            f"({draft.merchant_raw or '?'} {draft.total} {draft.currency})"
                        ),
                        details={
                            "draft_id": draft.draft_id,
                            "merchant_raw": draft.merchant_raw,
                            "total": draft.total,
                            "currency": draft.currency,
                            "txn_date": draft.txn_date,
                            "source_file": draft.source_file,
                        },
                        importance="medium",
                    )
                except Exception:
                    log.debug(
                        "Finance reconcile: activity_logger.log raised (non-fatal)",
                        exc_info=True,
                    )
        except Exception:
            log.exception(
                "Finance reconcile: commit_transaction failed for %s "
                "(will retry on next boot)",
                draft.draft_id,
            )
            failed += 1

    summary = {
        "scanned": scanned,
        "already_in_ledger": already_in_ledger,
        "recovered": recovered,
        "deduped": deduped,
        "failed": failed,
        "unreadable": unreadable,
        "cleaned_settled": cleaned_settled,
        "archived_duplicates": 0,  # Retained for clients of the original summary.
        "duplicate_candidates": duplicate_candidates,
        "ids_recovered": ids_recovered,
        "ids_deduped": ids_deduped,
        "ids_cleaned": ids_cleaned,
    }
    if has_more and last_visible:
        summary["next_after_draft_id"] = last_visible

    # Aggregate event so the user sees the catch-up pass without scrolling
    # through per-draft events.
    if activity_logger is not None and (
        recovered or failed or unreadable or deduped
        or cleaned_settled
    ):
        # High ONLY when a row was genuinely inserted (real silent-failure
        # recovery). Medium when something needs attention (failed/corrupt).
        # Low for housekeeping (dedup confirmations, leftover cleanup) —
        # steady-state bookkeeping is not news, and at high importance it
        # was the single biggest source of heads-up outreach spam (207
        # identical events in one week, measured 2026-08-13).
        if recovered:
            importance = "high"
        elif failed or unreadable:
            importance = "medium"
        else:
            importance = "low"
        try:
            activity_logger.log(
                category="finance",
                action="reconcile_pass_completed",
                summary=(
                    f"Reconciled finance pending: scanned={scanned} "
                    f"recovered={recovered} deduped={deduped} "
                    f"skipped={already_in_ledger} "
                    f"failed={failed} unreadable={unreadable} "
                    f"cleaned={cleaned_settled} archived_dupes=0"
                ),
                details=summary,
                importance=importance,
            )
        except Exception:
            log.debug(
                "Finance reconcile: aggregate activity log failed (non-fatal)",
                exc_info=True,
            )

    return summary


async def reconcile_archived_mirrors(
    ledger: Any,
    writer: Any | None,
    paths: Any | None,
    *,
    activity: Any | None = None,
    max_rows: int = 500,
) -> dict:
    """Move stale ``transactions/`` mirrors of ARCHIVED rows to ``archived/``.

    The route + agent-tool archive paths move the mirror inline as of
    2026-09-01 (chip task_974bb83a); this boot sweep is the safety net for
    archives that bypass them — the imports engine's retire path has no
    VaultWriter — and the one-time repair of drift accumulated before the
    fix. The DB is the sole authority and files only FOLLOW it: the sweep
    reads rows, never writes them, so it cannot resurrect or delete a
    transaction (the 2026-08-25 resurrection class is structurally
    unreachable here). Counts only ACTUAL moves — a row whose mirror is
    already right is not "repaired" (2026-08-13, Rule 20).
    """
    from agntspace.finance.storage import (
        archive_transaction_markdown,
        transaction_path,
    )

    report: dict = {"scanned": 0, "moved": 0, "failed": 0}
    if getattr(ledger, "privacy_withheld", False) is True:
        return {**report, "skipped": "strictly_private"}
    if writer is None or paths is None:
        report["skipped"] = "writer/paths not wired"
        return report
    try:
        rows = await ledger.list_transactions(status="archived", limit=max_rows)
    except Exception:
        log.exception("Mirror sweep: could not list archived rows")
        report["failed"] += 1
        return report
    for txn in rows:
        report["scanned"] += 1
        try:
            stale = paths.resolve(transaction_path(txn.txn_id, txn.txn_date))
        except Exception:  # pragma: no cover — defensive
            continue
        if not stale.exists():
            continue  # mirror already correct — not a repair, don't count one
        try:
            archive_transaction_markdown(writer, paths, txn)
            report["moved"] += 1
        except Exception:
            log.exception("Mirror sweep: move failed for %s", txn.txn_id)
            report["failed"] += 1
    if report["moved"] and activity is not None:
        try:
            activity.log(
                category="finance",
                action="archived_mirror_reconciled",
                summary=(
                    f"Moved {report['moved']} archived transaction mirror(s) "
                    "out of transactions/ — the files now match the ledger"
                ),
                details=report,
                importance="medium",
            )
        except Exception:  # pragma: no cover — activity is best-effort
            log.debug("Mirror sweep: activity log failed (non-fatal)", exc_info=True)
    return report


__all__ = ["archive_reconciled_duplicate", "reconcile_archived_mirrors", "reconcile_pending_drafts"]
