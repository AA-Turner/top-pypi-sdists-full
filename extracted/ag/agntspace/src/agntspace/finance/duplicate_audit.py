"""Retrospective duplicate audit over the verified finance ledger.

Pure engine (Rule 12): every threshold, normalization rule, and verdict
sentence comes from the ``duplicate_audit:`` block of the transaction-audit
skill's ``config/audit.yaml`` — the same skill whose ``dedup_rules`` gate NEW
drafts at ingest. This module never touches the database; callers hand it
already-loaded :class:`~agntspace.finance.types.Transaction` rows and filter
the result against the suppression store themselves.

Design + measured defaults: tasks/plan-finance-duplicate-audit.md. The three
duplicate classes and their evidence:

- ``exact``    — same merchant + currency + total + date. Document-backed
                 groups are adjudicated by vendor receipt number (normalized);
                 imported bank rows by line-item identity plus date
                 corroboration (several distinct duplicated groups on one
                 date is the overlapping-export fingerprint).
- ``year_off`` — document rows only: same merchant + total + calendar day in
                 different years. Only receipt evidence may accuse — equal
                 numbers convict, differing numbers acquit silently (annual
                 billing), missing numbers go to review.
- ``near_date``— imported rows 1..N days apart with identical line items.

Verdicts never mutate anything. Resolution (archive all but one member) is a
separate, owner-clicked act on the review surface.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from .types import Transaction

# Duplicate classes.
CLASS_EXACT = "exact"
CLASS_YEAR_OFF = "year_off"
CLASS_NEAR_DATE = "near_date"

# Verdicts, strongest first — the sort rank on the review surface.
VERDICT_CONFIRMED = "confirmed_duplicate"
VERDICT_LIKELY = "likely_duplicate"
VERDICT_REVIEW = "needs_review"
VERDICT_LEGIT = "likely_legit"

_VERDICT_RANK = {
    VERDICT_CONFIRMED: 0,
    VERDICT_LIKELY: 1,
    VERDICT_REVIEW: 2,
    VERDICT_LEGIT: 3,
}

_IMPORT_SOURCE = "data-import"


@dataclass(frozen=True, slots=True)
class GroupMember:
    """One transaction inside a duplicate group — the review row."""

    txn_id: str
    txn_date: str
    receipt_number: str
    receipt_number_norm: str
    document_type: str
    source_kind: str  # "doc" | "import" | "none"
    source_file: str
    created_at: str
    item_count: int


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    group_id: str
    dup_class: str
    verdict: str
    reason: str
    cause: str
    merchant_slug: str
    currency: str
    total: str
    surplus: str  # (n-1) × total — the over-count IF the group is a true dup
    corroboration: int  # distinct dup groups sharing this date (exact/import)
    items_identical: bool
    members: tuple[GroupMember, ...]
    suggested_keep: str  # deterministic keeper: most items, then oldest


@dataclass(frozen=True, slots=True)
class AuditResult:
    groups: tuple[DuplicateGroup, ...]
    empty_date_txn_ids: tuple[str, ...]
    tallies: dict  # verdict → {"groups": int, "surplus": str}
    surplus_total: str  # sum over non-legit groups


# ── Normalization primitives ─────────────────────────────────────────────


def normalize_receipt_number(raw: str, rn_cfg: Mapping) -> str:
    """Vendor receipt number → comparison key, per the YAML rules.

    Returns "" when the result is too short to be identity evidence —
    callers treat "" as "no readable number".
    """
    text = (raw or "").strip().upper()
    for ch in rn_cfg.get("strip_chars") or []:
        text = text.replace(str(ch).upper(), "")
    for src, dst in (rn_cfg.get("fold") or {}).items():
        text = text.replace(str(src).upper(), str(dst).upper())
    if len(text) < int(rn_cfg.get("min_length") or 3):
        return ""
    return text


def items_signature(txn: Transaction) -> tuple:
    """Order-independent line-item fingerprint: (description, amount) multiset."""
    parts = []
    for item in txn.items:
        desc = " ".join((item.description or "").casefold().split())
        parts.append((desc, _dec_str(item.amount)))
    return tuple(sorted(parts))


def source_kind(txn: Transaction) -> str:
    src = txn.source_file or ""
    if src == _IMPORT_SOURCE:
        return "import"
    return "doc" if src else "none"


def _dec_str(raw) -> str:
    # format(..., "f") because bare str(normalize()) renders 2590 as 2.59E+3
    # — scientific notation on a money field (caught live, 2026-09-01).
    try:
        return format(Decimal(str(raw or "0")).normalize(), "f")
    except (InvalidOperation, ValueError):
        return str(raw or "")


def _parse_date(raw: str) -> date | None:
    """Strict plausible-window-free ISO parse; the audit only needs validity."""
    try:
        y, m, d = (raw or "").split("-")
        return date(int(y), int(m), int(d))
    except (ValueError, AttributeError):
        return None


def group_key(txn_ids: Iterable[str]) -> str:
    """Stable id over the member set — the suppression key. A new member
    joining the group changes the key, so fresh evidence re-surfaces it."""
    joined = "|".join(sorted(txn_ids))
    return "dg-" + hashlib.sha1(joined.encode("utf-8")).hexdigest()[:12]


def suggest_keeper(members: Sequence[GroupMember]) -> str:
    """Deterministic keeper: richest read (most items), tie → earliest
    created_at, tie → lowest txn_id. Stated, never silent — the UI shows it
    pre-selected and the owner can flip it."""
    best = min(members, key=lambda m: (-m.item_count, m.created_at or "~", m.txn_id))
    return best.txn_id


async def load_verified_transactions(ledger) -> list[Transaction]:
    """Page through the FULL verified ledger. The audit is only honest over
    everything (Rule 20) — the route, the detector, and the agent tool all
    load through here so no surface audits a sample."""
    rows: list[Transaction] = []
    offset = 0
    page = 2000
    while True:
        batch = await ledger.list_transactions(status="verified", limit=page, offset=offset)
        rows.extend(batch)
        if len(batch) < page:
            return rows
        offset += len(batch)


def unresolved_summary(result: AuditResult, suppressed_keys: set[str]) -> dict:
    """The headline numbers every surface quotes (Rule 25 shared-path):
    unsuppressed groups whose verdict is a FINDING (likely_legit is an
    acquittal, not a finding), with their surplus and per-verdict tallies."""
    by_verdict: dict[str, int] = {}
    surplus = Decimal("0")
    groups = 0
    for g in result.groups:
        if g.verdict == VERDICT_LEGIT or g.group_id in suppressed_keys:
            continue
        groups += 1
        by_verdict[g.verdict] = by_verdict.get(g.verdict, 0) + 1
        try:
            surplus += Decimal(g.surplus or "0")
        except (InvalidOperation, ValueError):
            pass
    return {
        "groups": groups,
        "surplus": format(surplus, "f"),
        "by_verdict": by_verdict,
        "empty_date_rows": len(result.empty_date_txn_ids),
    }


# ── The audit ────────────────────────────────────────────────────────────


def find_duplicate_groups(txns: Sequence[Transaction], cfg: Mapping) -> AuditResult:
    """Compute every duplicate group + verdict over the given rows.

    Callers pass the ACTIVE verified ledger (never drafts — those have their
    own review) and filter the result against the suppression store.
    """
    rn_cfg = cfg.get("receipt_number") or {}
    causes = cfg.get("verdict_causes") or {}
    min_total = Decimal(str(cfg.get("min_total", "0.01")))
    near_max = int(cfg.get("near_date_max_days") or 3)
    near_needs_items = bool(cfg.get("near_date_requires_identical_items", True))
    corro_min = int(cfg.get("corroboration_min_groups") or 2)

    def cause_of(reason: str) -> str:
        return str(causes.get(reason) or reason.replace("_", " "))

    members: dict[str, GroupMember] = {}
    sigs: dict[str, tuple] = {}
    eligible: list[Transaction] = []
    empty_dates: list[str] = []
    for txn in txns:
        try:
            total = Decimal(str(txn.total or "0"))
        except (InvalidOperation, ValueError):
            total = Decimal("0")
        if _parse_date(txn.txn_date) is None:
            empty_dates.append(txn.txn_id)
            continue
        if total < min_total or not txn.merchant_slug:
            continue
        eligible.append(txn)
        members[txn.txn_id] = GroupMember(
            txn_id=txn.txn_id,
            txn_date=txn.txn_date,
            receipt_number=txn.receipt_number or "",
            receipt_number_norm=normalize_receipt_number(txn.receipt_number or "", rn_cfg),
            document_type=txn.document_type or "",
            source_kind=source_kind(txn),
            source_file=txn.source_file or "",
            created_at=txn.created_at or "",
            item_count=len(txn.items),
        )
        sigs[txn.txn_id] = items_signature(txn)

    # ── exact groups ────────────────────────────────────────────────────
    exact: dict[tuple, list[str]] = {}
    for txn in eligible:
        key = (txn.merchant_slug, txn.currency or "", _dec_str(txn.total), txn.txn_date)
        exact.setdefault(key, []).append(txn.txn_id)
    exact_groups = {k: v for k, v in exact.items() if len(v) > 1}

    # Date corroboration: distinct duplicated (merchant, total) pairs per date.
    per_date: dict[str, set] = {}
    for (merchant, _cur, total_s, txn_date), _ids in exact_groups.items():
        per_date.setdefault(txn_date, set()).add((merchant, total_s))

    groups: list[DuplicateGroup] = []

    for (merchant, currency, total_s, txn_date), ids in exact_groups.items():
        mem = tuple(members[i] for i in sorted(ids))
        kinds = {m.source_kind for m in mem}
        identical = len({sigs[i] for i in ids}) == 1
        corro = len(per_date.get(txn_date, set()))
        if kinds == {"doc"}:
            verdict, reason = _doc_verdict(mem)
        elif kinds == {"import"}:
            if identical and corro >= corro_min:
                verdict, reason = VERDICT_LIKELY, "overlap_window_identical_rows"
            elif identical:
                verdict, reason = VERDICT_REVIEW, "isolated_identical_pair"
            else:
                verdict, reason = VERDICT_LEGIT, "distinct_line_items"
        else:
            # Mixed sources never co-occurred in measurement; if they do,
            # a human decides.
            verdict, reason = VERDICT_REVIEW, "mixed_sources"
        groups.append(
            _mk_group(
                CLASS_EXACT, verdict, reason, cause_of(reason), merchant, currency,
                total_s, corro, identical, mem,
            )
        )

    # ── year-off groups (doc rows only) ─────────────────────────────────
    year_off: dict[tuple, list[str]] = {}
    for txn in eligible:
        if members[txn.txn_id].source_kind != "doc":
            continue
        parsed = _parse_date(txn.txn_date)
        if parsed is None:
            continue
        key = (txn.merchant_slug, txn.currency or "", _dec_str(txn.total), f"{parsed.month:02d}-{parsed.day:02d}")
        year_off.setdefault(key, []).append(txn.txn_id)
    for (merchant, currency, total_s, _mmdd), ids in year_off.items():
        dates = {members[i].txn_date for i in ids}
        if len(ids) < 2 or len(dates) < 2:
            continue  # single row, or all on one date — that's the exact class
        mem = tuple(members[i] for i in sorted(ids))
        norms = [m.receipt_number_norm for m in mem if m.receipt_number_norm]
        if len(norms) >= 2 and len(set(norms)) == 1:
            verdict, reason = VERDICT_CONFIRMED, "year_off_receipt_match"
        elif len(set(norms)) > 1:
            continue  # differing numbers acquit — annual billing, never emitted
        else:
            verdict, reason = VERDICT_REVIEW, "year_off_missing_number"
        groups.append(
            _mk_group(
                CLASS_YEAR_OFF, verdict, reason, cause_of(reason), merchant, currency,
                total_s, 0, len({sigs[i] for i in ids}) == 1, mem,
            )
        )

    # ── near-date components (import rows only) ─────────────────────────
    by_pair: dict[tuple, list[str]] = {}
    for txn in eligible:
        if members[txn.txn_id].source_kind != "import":
            continue
        by_pair.setdefault((txn.merchant_slug, txn.currency or "", _dec_str(txn.total)), []).append(txn.txn_id)
    for (merchant, currency, total_s), ids in by_pair.items():
        if len(ids) < 2:
            continue
        dated = sorted(ids, key=lambda i: members[i].txn_date)
        component: list[str] = [dated[0]]
        emitted: list[list[str]] = []
        for prev, cur in zip(dated, dated[1:], strict=False):
            d1, d2 = _parse_date(members[prev].txn_date), _parse_date(members[cur].txn_date)
            gap = (d2 - d1).days if d1 and d2 else 999
            if gap <= near_max:
                component.append(cur)
            else:
                emitted.append(component)
                component = [cur]
        emitted.append(component)
        for comp in emitted:
            dates = {members[i].txn_date for i in comp}
            if len(comp) < 2 or len(dates) < 2:
                continue  # single row, or same-date only — the exact class owns it
            identical = len({sigs[i] for i in comp}) == 1
            if near_needs_items and not identical:
                continue
            mem = tuple(members[i] for i in sorted(comp))
            groups.append(
                _mk_group(
                    CLASS_NEAR_DATE, VERDICT_REVIEW, "near_date_identical_rows",
                    cause_of("near_date_identical_rows"), merchant, currency,
                    total_s, 0, identical, mem,
                )
            )

    groups.sort(key=lambda g: (_VERDICT_RANK.get(g.verdict, 9), -Decimal(g.surplus or "0")))

    tallies: dict[str, dict] = {}
    surplus_total = Decimal("0")
    for g in groups:
        row = tallies.setdefault(g.verdict, {"groups": 0, "surplus": Decimal("0")})
        row["groups"] += 1
        row["surplus"] += Decimal(g.surplus or "0")
        if g.verdict != VERDICT_LEGIT:
            surplus_total += Decimal(g.surplus or "0")
    return AuditResult(
        groups=tuple(groups),
        empty_date_txn_ids=tuple(empty_dates),
        tallies={
            k: {"groups": v["groups"], "surplus": format(v["surplus"], "f")}
            for k, v in tallies.items()
        },
        surplus_total=format(surplus_total, "f"),
    )


def _doc_verdict(mem: Sequence[GroupMember]) -> tuple[str, str]:
    norms = [m.receipt_number_norm for m in mem]
    present = [n for n in norms if n]
    distinct = set(present)
    if len(present) == len(mem) and len(distinct) == 1:
        return VERDICT_CONFIRMED, "receipt_number_match"
    if len(present) >= 2 and len(distinct) == 1:
        return VERDICT_LIKELY, "partial_receipt_number_match"
    if len(distinct) > 1:
        doc_types = {m.document_type for m in mem if m.document_type}
        if len(doc_types) > 1:
            return VERDICT_LIKELY, "two_documents_one_purchase"
        return VERDICT_LEGIT, "distinct_receipt_numbers"
    return VERDICT_REVIEW, "missing_receipt_number"


def _mk_group(
    dup_class: str,
    verdict: str,
    reason: str,
    cause: str,
    merchant: str,
    currency: str,
    total_s: str,
    corroboration: int,
    items_identical: bool,
    mem: tuple[GroupMember, ...],
) -> DuplicateGroup:
    try:
        surplus = format(Decimal(total_s) * (len(mem) - 1), "f")
    except (InvalidOperation, ValueError):
        surplus = "0"
    return DuplicateGroup(
        group_id=group_key(m.txn_id for m in mem),
        dup_class=dup_class,
        verdict=verdict,
        reason=reason,
        cause=cause,
        merchant_slug=merchant,
        currency=currency,
        total=total_s,
        surplus=surplus,
        corroboration=corroboration,
        items_identical=items_identical,
        members=mem,
        suggested_keep=suggest_keeper(mem),
    )
