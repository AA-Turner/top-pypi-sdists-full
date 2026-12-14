"""Retrospective duplicate audit over the verified finance ledger.

Pure engine (Rule 12): every threshold, normalization rule, and verdict
sentence comes from the ``duplicate_audit:`` block of the transaction-audit
skill's ``config/audit.yaml`` — the same skill whose ``dedup_rules`` gate NEW
drafts at ingest. This module never touches the database; callers hand it
already-loaded :class:`~agntspace.finance.types.Transaction` rows (and the
per-row evidence the ledger holds, see below) and filter the result against
the suppression store themselves.

Design + measured defaults: tasks/plan-finance-duplicate-audit.md. The three
duplicate classes and their evidence:

- ``exact``    — same merchant + currency + total + date. Document-backed
                 groups are adjudicated by what the images show when they have
                 been read (barcode, card reference, printed time), else by
                 vendor receipt number (normalized). Imported rows by what
                 their source says about them (below), else by line-item
                 identity plus date corroboration.
- ``year_off`` — document rows only: same merchant + total + calendar day in
                 different years. Only receipt evidence may accuse — equal
                 numbers convict, differing numbers acquit silently (annual
                 billing), missing numbers go to review.
- ``near_date``— imported rows 1..N days apart with identical line items.

A row belongs to at most ONE group: the exact class claims its members first,
and the other classes only form groups from rows no earlier group claimed.
Before 2026-12-11 one pair could sit in an exact group AND inside a near-date
group, and its amount was counted twice in the surplus.

Evidence per row (``evidence`` argument, keyed by txn_id; every key optional):

- ``source_kind`` — ``register`` (rows a person typed into their own records,
  each row deliberate) or ``bank_export`` (statement rows, where a duplicate
  can only come from importing an overlapping export twice). Unknown when
  absent: the engine then keeps its older, weaker rules.
- ``entered_at`` — when the source row was typed in.
- ``source_record`` / ``source_item`` — the source's row id and the thing it
  points at.
- ``identity`` — what an optical read of the receipt image found (barcode
  digits, card reference, printed date and time…); see receipt_identity.py.
- ``image_fingerprint`` — a perceptual fingerprint of the image.

Verdicts never mutate anything. Resolution (archive all but one member) is a
separate, owner-clicked act on the review surface.
"""

from __future__ import annotations

import asyncio
import hashlib
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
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

# Source kinds an import can declare (evidence ``source_kind``).
SOURCE_REGISTER = "register"
SOURCE_BANK_EXPORT = "bank_export"

# Pairwise image verdicts (receipt_identity.compare_identity).
IMAGES_SAME = "same"
IMAGES_DIFFERENT = "different"
IMAGES_UNKNOWN = "unknown"
# Group-level image summaries (_images_verdict) beyond same / different.
IMAGES_PARTLY_SAME = "partly_same"
IMAGES_PARTLY_DIFFERENT = "partly_different"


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
    # Evidence the review row shows beside the verdict (all optional).
    entered_at: str = ""
    source_record: str = ""
    source_item: str = ""
    identity: tuple = ()  # sorted (field, value) pairs from an optical read
    identity_read_at: str = ""  # set once read, even when nothing was legible
    image_fingerprint: str = ""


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
    images: str = ""  # same | different | partly_same | partly_different | "" (not compared)


@dataclass(frozen=True, slots=True)
class AuditResult:
    groups: tuple[DuplicateGroup, ...]
    empty_date_txn_ids: tuple[str, ...]
    tallies: dict  # verdict → {"groups": int, "surplus": str}
    surplus_total: str  # sum over non-legit groups


# ── Normalization primitives ─────────────────────────────────────────────


def strip_control_chars(raw: str) -> str:
    """Remove control characters (NUL and the like) from an identifier.

    Deterministic (Unicode category ``Cc``), not a content judgment: an
    extracted receipt number like ``2402\\x002808`` is the same number with a
    byte the reader should never have emitted.
    """
    return "".join(ch for ch in (raw or "") if unicodedata.category(ch) != "Cc")


def normalize_receipt_number(raw: str, rn_cfg: Mapping) -> str:
    """Vendor receipt number → comparison key, per the YAML rules.

    Returns "" when the result is too short to be identity evidence —
    callers treat "" as "no readable number".
    """
    text = strip_control_chars(raw).strip().upper()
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


def _parse_moment(raw: str) -> datetime | None:
    """ISO date-time (``T`` or space separated, seconds optional), naive."""
    text = (raw or "").strip().replace("T", " ")
    if not text:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[: len("2000-01-01 00:00:00")], fmt)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.replace(tzinfo=None)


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
    snapshot = getattr(ledger, "verified_snapshot", None)
    if snapshot is not None:
        # The ledger's revision-cached copy of the same full set.
        return list(await snapshot())
    rows: list[Transaction] = []
    offset = 0
    page = 2000
    while True:
        batch = await ledger.list_transactions(status="verified", limit=page, offset=offset)
        rows.extend(batch)
        if len(batch) < page:
            return rows
        offset += len(batch)


async def run_duplicate_audit(ledger, cfg: Mapping) -> AuditResult:
    """The ONE audit entry point the route, the detector and the agent tool
    share (Rule 25): the full verified ledger plus every row's evidence.

    A ledger without the evidence store (older test doubles) audits with no
    evidence, which is the engine's pre-evidence behaviour.
    """
    txns = await load_verified_transactions(ledger)
    evidence: dict = {}
    getter = getattr(ledger, "get_txn_evidence", None)
    if getter is not None:
        evidence = await getter()
    # Pure CPU over the whole ledger: off the event loop.
    return await asyncio.to_thread(find_duplicate_groups, txns, cfg, evidence=evidence)


def unread_document_members(
    result: AuditResult,
    suppressed_keys: set[str],
    *,
    limit: int,
) -> list[str]:
    """Document rows of same-date groups whose image has not been read yet,
    strongest verdict first, at most ``limit``.

    Acquitted groups are included on purpose: the receipt-number acquittal is
    exactly where a misread number hides a duplicate (the Bauhaus 197.10
    receipt photographed three times, measured 2026-12-11).
    """
    out: list[str] = []
    for g in result.groups:
        if g.dup_class != CLASS_EXACT or g.group_id in suppressed_keys:
            continue
        if {m.source_kind for m in g.members} != {"doc"}:
            continue
        for m in g.members:
            if not m.identity_read_at and m.txn_id not in out:
                out.append(m.txn_id)
                if len(out) >= limit:
                    return out
    return out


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


# ── Optical comparison ───────────────────────────────────────────────────


def _norm_identity_value(value) -> str:
    """Compare identity fields on letters and digits only, case-folded:
    ``REF: 006436 567766 KF1`` and ``006436567766KF1`` are one reference."""
    text = strip_control_chars(str(value or ""))
    return "".join(ch for ch in text.casefold() if ch.isalnum())


def _values_match(a: str, b: str, min_partial: int) -> bool:
    """Equal, or one contains the other when the shorter is long enough to
    name one purchase: a read that kept the printed label (``REF 006436…``)
    or the seconds (``…14:41:00``) still matches one that did not. A bare
    date (8 characters) is never long enough to match a date and time."""
    if a == b:
        return True
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    return min_partial > 0 and len(short) >= min_partial and short in long_


def fingerprint_distance(a: str, b: str) -> int | None:
    """Hamming distance between two hex fingerprints, None when unusable."""
    if not a or not b or len(a) != len(b):
        return None
    try:
        return bin(int(a, 16) ^ int(b, 16)).count("1")
    except ValueError:
        return None


def compare_identity(a: GroupMember, b: GroupMember, optical_cfg: Mapping) -> str:
    """Same receipt, different receipts, or unknown — from what the images show.

    Near-identical image fingerprints mean one photo stored twice. Otherwise
    the strong fields named in the YAML decide: at least one equal and none
    different → same; at least ``min_conflicts`` different and none equal →
    different; anything else (nothing comparable, or the reads disagree with
    each other) → unknown, which never moves a verdict.
    """
    max_distance = optical_cfg.get("fingerprint_max_distance")
    if max_distance is not None:
        dist = fingerprint_distance(a.image_fingerprint, b.image_fingerprint)
        if dist is not None and dist <= int(max_distance):
            return IMAGES_SAME
    if not a.identity or not b.identity:
        return IMAGES_UNKNOWN
    ia, ib = dict(a.identity), dict(b.identity)
    min_partial = int(optical_cfg.get("min_partial_chars") or 0)
    matches = conflicts = 0
    for field in optical_cfg.get("strong_fields") or []:
        va, vb = _norm_identity_value(ia.get(field)), _norm_identity_value(ib.get(field))
        if not va or not vb:
            continue
        if _values_match(va, vb, min_partial):
            matches += 1
        else:
            conflicts += 1
    min_conflicts = int(optical_cfg.get("min_conflicts") or 1)
    if matches and not conflicts:
        return IMAGES_SAME
    if conflicts >= min_conflicts and not matches:
        return IMAGES_DIFFERENT
    return IMAGES_UNKNOWN


def _images_verdict(mem: Sequence[GroupMember], optical_cfg: Mapping) -> str:
    """One word for the whole group, over every pair of members.

    ``same`` / ``different`` — every pair agrees. ``partly_same`` — some pair
    shows one receipt and the rest could not be compared or disagree.
    ``partly_different`` — some pair differs, none is the same. "" — nothing
    could be compared, so the surface says "not compared".
    """
    results = set()
    for i, a in enumerate(mem):
        for b in mem[i + 1 :]:
            results.add(compare_identity(a, b, optical_cfg))
    if results == {IMAGES_SAME}:
        return IMAGES_SAME
    if results == {IMAGES_DIFFERENT}:
        return IMAGES_DIFFERENT
    if IMAGES_SAME in results:
        return IMAGES_PARTLY_SAME
    if IMAGES_DIFFERENT in results:
        return IMAGES_PARTLY_DIFFERENT
    return ""


# ── The audit ────────────────────────────────────────────────────────────


def find_duplicate_groups(
    txns: Sequence[Transaction],
    cfg: Mapping,
    evidence: Mapping[str, Mapping] | None = None,
) -> AuditResult:
    """Compute every duplicate group + verdict over the given rows.

    Callers pass the ACTIVE verified ledger (never drafts — those have their
    own review) and filter the result against the suppression store.
    """
    evidence = evidence or {}
    rn_cfg = cfg.get("receipt_number") or {}
    causes = cfg.get("verdict_causes") or {}
    optical_cfg = cfg.get("optical") or {}
    register_cfg = cfg.get("register_source") or {}
    placeholders = {str(p) for p in (cfg.get("placeholder_merchants") or [])}
    min_total = Decimal(str(cfg.get("min_total", "0.01")))
    near_max = int(cfg.get("near_date_max_days") or 3)
    near_needs_items = bool(cfg.get("near_date_requires_identical_items", True))
    corro_min = int(cfg.get("corroboration_min_groups") or 2)

    def cause_of(reason: str) -> str:
        return str(causes.get(reason) or reason.replace("_", " "))

    members: dict[str, GroupMember] = {}
    sigs: dict[str, tuple] = {}
    kinds_of_source: dict[str, str] = {}
    origins: dict[str, str] = {}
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
        ev = evidence.get(txn.txn_id) or {}
        kind = source_kind(txn)
        record = str(ev.get("source_record") or "")
        origin = record
        if not origin and kind == "import":
            # Without declared evidence, the import's line items still carry
            # the source record they came from (``item_code``). One source
            # record can hold several ledger rows (a loan payment's interest
            # and amortization), so this is NOT a row identity — it only
            # tells corroboration that two groups came from the same records.
            codes = sorted({(i.item_code or "").strip() for i in txn.items})
            if codes and all(codes):
                origin = "|".join(codes)
        origins[txn.txn_id] = origin
        identity = ev.get("identity") or {}
        members[txn.txn_id] = GroupMember(
            txn_id=txn.txn_id,
            txn_date=txn.txn_date,
            receipt_number=strip_control_chars(txn.receipt_number or ""),
            receipt_number_norm=normalize_receipt_number(txn.receipt_number or "", rn_cfg),
            document_type=txn.document_type or "",
            source_kind=kind,
            source_file=txn.source_file or "",
            created_at=txn.created_at or "",
            item_count=len(txn.items),
            entered_at=str(ev.get("entered_at") or ""),
            source_record=record,
            source_item=str(ev.get("source_item") or ""),
            identity=tuple(sorted(
                (str(k), str(v)) for k, v in identity.items() if v not in (None, "")
            )) if isinstance(identity, Mapping) else (),
            identity_read_at=str(ev.get("identity_read_at") or ""),
            image_fingerprint=str(ev.get("image_fingerprint") or ""),
        )
        kinds_of_source[txn.txn_id] = str(ev.get("source_kind") or "")
        sigs[txn.txn_id] = items_signature(txn)

    claimed: set[str] = set()

    # ── exact groups ────────────────────────────────────────────────────
    exact: dict[tuple, list[str]] = {}
    for txn in eligible:
        key = (txn.merchant_slug, txn.currency or "", _dec_str(txn.total), txn.txn_date)
        exact.setdefault(key, []).append(txn.txn_id)
    exact_groups = {k: v for k, v in exact.items() if len(v) > 1}

    # Date corroboration (overlapping-export fingerprint): on each date, the
    # duplicated (merchant, total) pairs and the source rows they came from.
    # A group is corroborated only by OTHER groups: never by one on a
    # placeholder merchant (it names no shop to have been exported twice), and
    # never by one sharing a source row with it (two amounts of the same
    # source row are one event, not two).
    per_date: dict[str, list[tuple[tuple, str, set[str]]]] = {}
    for key, ids in exact_groups.items():
        records = {origins[i] for i in ids if origins[i]}
        per_date.setdefault(key[3], []).append((key, key[0], records))

    def corroboration(own_key: tuple, ids: Sequence[str]) -> int:
        own = {origins[i] for i in ids if origins[i]}
        count = 1  # the group itself, as before 2026-12-11
        for key, other_merchant, other_records in per_date.get(own_key[3], []):
            if key == own_key or other_merchant in placeholders:
                continue
            if own & other_records:
                continue
            count += 1
        return count

    groups: list[DuplicateGroup] = []

    for exact_key, ids in exact_groups.items():
        merchant, currency, total_s, _txn_date = exact_key
        mem = tuple(members[i] for i in sorted(ids))
        kinds = {m.source_kind for m in mem}
        identical = len({sigs[i] for i in ids}) == 1
        corro = corroboration(exact_key, ids)
        images = ""
        if kinds == {"doc"}:
            images = _images_verdict(mem, optical_cfg)
            verdict, reason = _doc_verdict(mem, images)
        elif kinds == {"import"}:
            verdict, reason = _import_exact_verdict(
                mem, [kinds_of_source[i] for i in ids], identical, corro, corro_min,
                merchant in placeholders, register_cfg,
            )
        else:
            # Mixed sources never co-occurred in measurement; if they do,
            # a human decides.
            verdict, reason = VERDICT_REVIEW, "mixed_sources"
        claimed.update(ids)
        groups.append(
            _mk_group(
                CLASS_EXACT, verdict, reason, cause_of(reason), merchant, currency,
                total_s, corro, identical, mem, images=images,
            )
        )

    # ── year-off groups (doc rows only, unclaimed) ──────────────────────
    year_off: dict[tuple, list[str]] = {}
    for txn in eligible:
        if txn.txn_id in claimed or members[txn.txn_id].source_kind != "doc":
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
        claimed.update(ids)
        groups.append(
            _mk_group(
                CLASS_YEAR_OFF, verdict, reason, cause_of(reason), merchant, currency,
                total_s, 0, len({sigs[i] for i in ids}) == 1, mem,
            )
        )

    # ── near-date components (import rows only, unclaimed) ──────────────
    by_pair: dict[tuple, list[str]] = {}
    for txn in eligible:
        if txn.txn_id in claimed or members[txn.txn_id].source_kind != "import":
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
            if {kinds_of_source[i] for i in comp} == {SOURCE_REGISTER}:
                # Each row was typed in by a person with its own date: the
                # source says these are separate purchases.
                verdict, reason = VERDICT_LEGIT, "register_distinct_dates"
            else:
                verdict, reason = VERDICT_REVIEW, "near_date_identical_rows"
            claimed.update(comp)
            groups.append(
                _mk_group(
                    CLASS_NEAR_DATE, verdict, reason, cause_of(reason), merchant,
                    currency, total_s, 0, identical, mem,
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


def _import_exact_verdict(
    mem: Sequence[GroupMember],
    declared: Sequence[str],
    identical: bool,
    corro: int,
    corro_min: int,
    placeholder: bool,
    register_cfg: Mapping,
) -> tuple[str, str]:
    """Imported rows on one date: what their source says decides.

    ``register`` (a person typed each row): one source row imported twice is a
    duplicate; the same purchase typed in again in a later sitting is likely
    one; rows typed in one sitting are the owner's call. ``bank_export`` or
    unknown keeps the overlapping-export rules, which only make sense for
    statement rows.
    """
    if not identical:
        return VERDICT_LEGIT, "distinct_line_items"
    records = [m.source_record for m in mem if m.source_record]
    if len(records) != len(set(records)):
        return VERDICT_CONFIRMED, "same_source_record"
    if set(declared) == {SOURCE_REGISTER}:
        moments = [_parse_moment(m.entered_at) for m in mem]
        if any(t is None for t in moments):
            return VERDICT_REVIEW, "register_missing_entry_time"
        hours = float(register_cfg.get("reentry_min_hours") or 12)
        ordered = sorted(t for t in moments if t is not None)
        spread = (ordered[-1] - ordered[0]).total_seconds() / 3600.0
        if spread >= hours:
            return VERDICT_LIKELY, "register_reentered_later"
        return VERDICT_REVIEW, "register_same_sitting"
    if placeholder:
        return VERDICT_REVIEW, "placeholder_identity"
    if corro >= corro_min:
        return VERDICT_LIKELY, "overlap_window_identical_rows"
    return VERDICT_REVIEW, "isolated_identical_pair"


def _doc_verdict(mem: Sequence[GroupMember], images: str = "") -> tuple[str, str]:
    """Document rows: the images decide when every pair agrees; otherwise the
    receipt numbers, and an image that contradicts a number-based acquittal
    sends the group to review instead of letting the acquittal stand."""
    if images == IMAGES_SAME:
        return VERDICT_CONFIRMED, "images_same_receipt"
    if images == IMAGES_DIFFERENT:
        return VERDICT_LEGIT, "images_different_receipts"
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
        if images == IMAGES_PARTLY_SAME:
            return VERDICT_REVIEW, "images_contradict_numbers"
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
    *,
    images: str = "",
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
        images=images,
    )
