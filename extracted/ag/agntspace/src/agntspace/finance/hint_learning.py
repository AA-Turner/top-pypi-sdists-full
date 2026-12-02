"""Self-learning extraction hints — auto-propose a per-merchant hint when
the user keeps correcting the SAME merchant the SAME way.

The pipeline already learns CATEGORY/PROJECT (merchant defaults + history
consensus + Bayesian trust). The genuine gap this closes is
EXTRACTION-STRUCTURE learning: per-merchant ``extraction_hints`` (the free
text prepended to the vision prompt on a trouble re-extract) were MANUAL —
the user had to notice the pattern and author the hint by hand.

This module is the analyzer half of the Rule-21 loop:

    capture  →  analyze  →  propose  →  user approves  →  apply
    ───────     ───────     ───────     ──────────────     ─────
    correct_    this        capability_   finance route     existing
    draft       module      proposals     writes merchant   re-extract
    records     (pure)      store          .extraction_hints  reads it
    a delta

It is **suggest-only**. NEVER auto-writes a merchant hint — every proposal
goes through the user-approval surface (the unified /proposals inbox). The
session-107 entity-dedup lesson applies: deterministic patterns surface as
proposals, the user decides.

Design:

- **Pure functions + explicit Paths.** No engine/DB coupling — mirrors
  ``reconcile.py`` / ``migrations.py`` so it unit-tests without the full
  ingest stack. The engine resolves the store dirs from its ``VaultPaths``
  and passes them in.
- **Only LEARNABLE corrections produce hints.** Item-removal (the user
  deleted a structural/payment line the global filter missed for this
  merchant) and CATEGORICAL field changes (currency / payment_method /
  document_type). Numeric fields (total / tax / subtotal / discount) vary
  per receipt — they can't generalise to a hint, so they're ignored.
  ``merchant_raw`` changes are identity corrections, not hints — also
  ignored.
- **Conservative threshold + cooldown.** A pattern must recur
  ``min_occurrences`` times before it's proposed; a rejected pattern is
  cooled down for ``cooldown_days`` so the user isn't re-pestered.
- **Idempotent + bounded.** Correction log is a per-merchant JSONL capped
  at the last N events. The proposal store (``capability_proposals``) is
  keyed on ``(merchant_slug, signature)`` so re-running overwrites rather
  than piling up.
- **Never raises.** Every entry point swallows its own exceptions — a
  broken hint-learner must never break ``correct_draft``.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .types import TransactionDraft

log = logging.getLogger(__name__)


# ── Config ───────────────────────────────────────────────────────────

# arch:deterministic — degraded-mode fallback for a missing/broken skill
# config. The canonical knobs live in
# defaults/skills/_meta/finance-hint-learning/config/learning.yaml.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — degraded-mode fallback; canonical knobs in finance-hint-learning/config/learning.yaml
    "enabled": True,
    "min_occurrences": 2,
    "cooldown_days": 30,
    "max_corrections_tracked": 50,
    # A number-format pattern (dropped thousands group) generalises from a
    # SINGLE example — the locale doesn't change per receipt — so it proposes
    # sooner than categorical patterns. Still suggest-only + cooldown-gated.
    "format_min_occurrences": 1,
}

# arch:deterministic — the categorical draft fields a per-merchant hint can
# generalise. Numeric fields (total/tax/subtotal/discount_total) vary per
# receipt; merchant_raw is an identity correction, not a hint. Adding a
# field here means the analyzer will learn from corrections to it.
_LEARNABLE_FIELDS: tuple[str, ...] = ("currency", "payment_method", "document_type")  # arch:deterministic — categorical draft field identifiers (technical keys, not strategy)


def resolve_config(skill_loader: Any) -> dict[str, Any]:
    """Resolve the learning config from the skill YAML, fail-open to defaults.

    Never raises — a broken loader / missing file / malformed YAML all
    return ``_FALLBACK_CONFIG``.
    """
    cfg = dict(_FALLBACK_CONFIG)
    if skill_loader is None:
        return cfg
    try:
        raw = skill_loader.load_skill_config_file(
            "finance-hint-learning", "learning.yaml",
        )
    except Exception:
        log.debug("hint-learning config load failed", exc_info=True)
        return cfg
    if not isinstance(raw, dict):
        return cfg
    if "enabled" in raw:
        cfg["enabled"] = bool(raw["enabled"])
    for key in (
        "min_occurrences",
        "cooldown_days",
        "max_corrections_tracked",
        "format_min_occurrences",
    ):
        if key in raw:
            try:
                v = int(raw[key])
                if v >= 1:
                    cfg[key] = v
            except (TypeError, ValueError):
                pass
    return cfg


# ── Delta ────────────────────────────────────────────────────────────


def _norm_desc(text: str) -> str:
    """Normalise a line-item description for cross-correction comparison."""
    return " ".join((text or "").strip().lower().split())


# arch:deterministic — keyword the existing-hints check uses to avoid
# re-proposing a number-format hint the user already authored.
_NUMBER_FORMAT_KEYWORD = "thousands"


def _amt(raw: str) -> float | None:
    """Parse a CANONICAL amount string ("1399.80") to float, or None.

    Draft amounts are already normalised (dot decimal, no grouping) by the
    time a correction is recorded, so a plain ``float`` is sufficient.
    """
    try:
        return float(str(raw or "").strip())
    except (TypeError, ValueError):
        return None


def _is_thousands_restore(before_amt: str, after_amt: str) -> bool:
    """True iff ``after`` is ``before`` with a dropped thousands group restored.

    The signature of the canonical bug (a Swedish "1 399,80" read as quantity
    1 × 399,80, so the line amount lands as 399.80 instead of 1399.80): the
    corrected amount has the SAME cents, a LARGER magnitude, and the original's
    integer digits as a strict trailing suffix (399 → 1399, 50 → 1050).
    Conservative on purpose — a full re-read with different cents is NOT a
    format signal.
    """
    b = _amt(before_amt)
    a = _amt(after_amt)
    if b is None or a is None:
        return False
    if abs(a) <= abs(b):
        return False
    bi, bf = divmod(round(abs(b) * 100), 100)
    ai, af = divmod(round(abs(a) * 100), 100)
    if bf != af or bi <= 0:
        return False
    bs, as_ = str(bi), str(ai)
    return len(as_) > len(bs) and as_.endswith(bs)


def compute_correction_delta(
    before: TransactionDraft, after: TransactionDraft,
) -> dict[str, Any]:
    """Structured before→after delta for the LEARNABLE corrections only.

    Returns ``{field_changes, items_removed, items_added}`` where:
      * ``field_changes`` maps each changed CATEGORICAL field (see
        ``_LEARNABLE_FIELDS``) to ``{"from": old, "to": new}``. Numeric +
        merchant_raw changes are deliberately excluded.
      * ``items_removed`` / ``items_added`` are normalised descriptions of
        line items dropped / added by the correction.
    """
    field_changes: dict[str, dict[str, str]] = {}
    for fname in _LEARNABLE_FIELDS:
        old = str(getattr(before, fname, "") or "").strip()
        new = str(getattr(after, fname, "") or "").strip()
        # Only learn when BOTH sides are non-empty (a fill-in from blank is
        # the model finally reading the field, not a correction to learn).
        if old and new and old != new:
            field_changes[fname] = {"from": old, "to": new}

    before_descs: dict[str, str] = {}
    for it in before.items:
        nd = _norm_desc(it.description)
        if nd:
            before_descs.setdefault(nd, it.description.strip())
    after_descs = {_norm_desc(it.description) for it in after.items if _norm_desc(it.description)}

    items_removed = [before_descs[nd] for nd in before_descs if nd not in after_descs]
    added: list[str] = []
    before_set = set(before_descs.keys())
    for it in after.items:
        nd = _norm_desc(it.description)
        if nd and nd not in before_set:
            added.append(it.description.strip())

    # Number-format corrections: a line item present on BOTH sides whose amount
    # was corrected by restoring a dropped thousands group (399.80 → 1399.80).
    # Signals the merchant's receipts use space/dot thousands grouping the model
    # collapsed or mis-segmented into quantity × price.
    after_amt_by_desc: dict[str, str] = {}
    for it in after.items:
        nd = _norm_desc(it.description)
        if nd:
            after_amt_by_desc.setdefault(nd, it.amount)
    format_corrections: list[dict[str, str]] = []
    for it in before.items:
        nd = _norm_desc(it.description)
        if not nd or nd not in after_amt_by_desc:
            continue
        new_amt = after_amt_by_desc[nd]
        if _is_thousands_restore(it.amount, new_amt):
            format_corrections.append(
                {"desc": it.description.strip(), "from": it.amount, "to": new_amt},
            )

    return {
        "field_changes": field_changes,
        "items_removed": items_removed,
        "items_added": added,
        "format_corrections": format_corrections,
    }


def delta_is_learnable(delta: dict[str, Any]) -> bool:
    """True iff the delta carries something the analyzer could learn from."""
    if not isinstance(delta, dict):
        return False
    return (
        bool(delta.get("field_changes"))
        or bool(delta.get("items_removed"))
        or bool(delta.get("format_corrections"))
    )


# ── Correction-event store (JSONL per merchant) ──────────────────────


def _corrections_file(corrections_dir: Path, merchant_slug: str) -> Path:
    safe = "".join(c for c in (merchant_slug or "") if c.isalnum() or c in "-_") or "unknown"
    return Path(corrections_dir) / f"{safe}.jsonl"


def record_correction(
    corrections_dir: Path,
    merchant_slug: str,
    delta: dict[str, Any],
    *,
    when: str,
    cap: int = 50,
) -> None:
    """Append one correction event to the per-merchant JSONL log.

    Bounded — keeps only the most recent ``cap`` events so a heavily-edited
    merchant doesn't grow an unbounded log. Never raises.
    """
    if not merchant_slug:
        return
    try:
        cdir = Path(corrections_dir)
        cdir.mkdir(parents=True, exist_ok=True)
        path = _corrections_file(cdir, merchant_slug)
        event = {
            "when": when,
            "field_changes": delta.get("field_changes") or {},
            "items_removed": delta.get("items_removed") or [],
            "format_corrections": delta.get("format_corrections") or [],
        }
        existing = load_corrections(cdir, merchant_slug)
        existing.append(event)
        if cap > 0 and len(existing) > cap:
            existing = existing[-cap:]
        tmp = path.with_suffix(".jsonl.tmp")
        tmp.write_text(
            "\n".join(json.dumps(e) for e in existing) + "\n", encoding="utf-8",
        )
        tmp.replace(path)
    except Exception:
        log.debug("record_correction failed for %s", merchant_slug, exc_info=True)


def load_corrections(corrections_dir: Path, merchant_slug: str) -> list[dict[str, Any]]:
    """Read the per-merchant correction log. Tolerates corrupt lines."""
    path = _corrections_file(Path(corrections_dir), merchant_slug)
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if isinstance(obj, dict):
                out.append(obj)
    except Exception:
        log.debug("load_corrections failed for %s", merchant_slug, exc_info=True)
    return out


# ── Cooldown (rejected patterns) ─────────────────────────────────────


def record_rejection(
    cooldown_path: Path, merchant_slug: str, signature: str, *, days: int, now: str | None = None,
) -> None:
    """Record that the user rejected a (merchant, signature) hint pattern.

    Stored as a JSON map ``{"<slug>::<signature>": "<expiry-iso>"}``. The
    analyzer skips any candidate whose signature is still cooled down.
    Never raises.
    """
    try:
        path = Path(cooldown_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = _load_cooldowns(path)
        base = _parse_iso(now) if now else datetime.now(UTC)
        expiry = base + timedelta(days=max(1, int(days)))
        data[_cooldown_key(merchant_slug, signature)] = expiry.strftime(
            "%Y-%m-%dT%H:%M:%SZ",
        )
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)
    except Exception:
        log.debug("record_rejection failed for %s/%s", merchant_slug, signature, exc_info=True)


def is_rejected(
    cooldown_path: Path, merchant_slug: str, signature: str, *, now: str | None = None,
) -> bool:
    """True iff the (merchant, signature) pattern is under an active cooldown."""
    try:
        data = _load_cooldowns(Path(cooldown_path))
    except Exception:
        return False
    expiry_iso = data.get(_cooldown_key(merchant_slug, signature))
    if not expiry_iso:
        return False
    try:
        expiry = _parse_iso(expiry_iso)
    except Exception:
        return False
    current = _parse_iso(now) if now else datetime.now(UTC)
    return current < expiry


def _cooldown_key(merchant_slug: str, signature: str) -> str:
    return f"{merchant_slug}::{signature}"


def _load_cooldowns(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _parse_iso(value: str) -> datetime:
    """Parse an ISO timestamp, tolerating the trailing-Z form."""
    s = str(value).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt


# ── Analyzer (pure) ──────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class HintCandidate:
    """One proposed per-merchant extraction hint backed by repeated corrections."""

    merchant_slug: str
    pattern_kind: str       # "item_removal" | "field_change"
    signature: str          # stable dedup/cooldown key
    hint_text: str          # the proposed extraction_hints line
    evidence_count: int     # how many corrections support it
    examples: list[str] = field(default_factory=list)


def _hint_already_addressed(existing_hints: str, keyword: str) -> bool:
    """Cheap substring check — has the user already authored a hint that
    mentions this keyword? Avoids re-proposing what's already covered."""
    if not existing_hints or not keyword:
        return False
    return keyword.strip().lower() in existing_hints.lower()


def analyze_corrections(
    events: list[dict[str, Any]],
    *,
    merchant_slug: str,
    min_occurrences: int,
    existing_hints: str = "",
    format_min_occurrences: int | None = None,
) -> list[HintCandidate]:
    """Detect repeated correction patterns → propose extraction hints.

    Two pattern families:

    1. **Item removal** — the same line description removed across
       ``min_occurrences`` corrections. The user keeps deleting a
       structural/payment line the global filter missed for THIS merchant.
       Hint: exclude that line.
    2. **Categorical field change** — the same ``(field, from, to)`` across
       ``min_occurrences`` corrections. e.g. currency always corrected
       EUR→SEK. Hint: this merchant's receipts use the corrected value.

    Candidates whose keyword already appears in ``existing_hints`` are
    suppressed (already covered). Returns sorted by evidence_count desc.
    Pure — no I/O, no cooldown check (the caller applies cooldowns).
    """
    if min_occurrences < 1:
        min_occurrences = 1
    fmt_min = format_min_occurrences if format_min_occurrences is not None else min_occurrences
    if fmt_min < 1:
        fmt_min = 1

    removal_counts: dict[str, int] = {}
    removal_display: dict[str, str] = {}
    field_counts: dict[tuple[str, str, str], int] = {}
    format_count = 0
    format_examples: list[str] = []

    for ev in events:
        if not isinstance(ev, dict):
            continue
        for desc in ev.get("items_removed") or []:
            nd = _norm_desc(str(desc))
            if not nd:
                continue
            removal_counts[nd] = removal_counts.get(nd, 0) + 1
            removal_display.setdefault(nd, str(desc).strip())
        fc = ev.get("field_changes") or {}
        if isinstance(fc, dict):
            for fname, change in fc.items():
                if not isinstance(change, dict):
                    continue
                old = str(change.get("from", "")).strip()
                new = str(change.get("to", "")).strip()
                if fname in _LEARNABLE_FIELDS and old and new:
                    key = (str(fname), old, new)
                    field_counts[key] = field_counts.get(key, 0) + 1
        for fcr in ev.get("format_corrections") or []:
            if not isinstance(fcr, dict):
                continue
            format_count += 1
            if len(format_examples) < 3:
                format_examples.append(
                    f"{fcr.get('from', '?')} -> {fcr.get('to', '?')}",
                )

    candidates: list[HintCandidate] = []

    for nd, count in removal_counts.items():
        if count < min_occurrences:
            continue
        display = removal_display.get(nd, nd)
        if _hint_already_addressed(existing_hints, display):
            continue
        candidates.append(
            HintCandidate(
                merchant_slug=merchant_slug,
                pattern_kind="item_removal",
                signature=f"item_removal:{nd}",
                hint_text=(
                    f"Receipts from this merchant often print a "
                    f"'{display}' line that is NOT a purchased product "
                    f"(it is a payment / structural row). Do NOT extract "
                    f"it as a line item."
                ),
                evidence_count=count,
                examples=[display],
            ),
        )

    for (fname, old, new), count in field_counts.items():
        if count < min_occurrences:
            continue
        if _hint_already_addressed(existing_hints, new):
            continue
        hint_text = _field_hint_text(fname, old, new)
        if not hint_text:
            continue
        candidates.append(
            HintCandidate(
                merchant_slug=merchant_slug,
                pattern_kind="field_change",
                signature=f"field_change:{fname}:{old.lower()}:{new.lower()}",
                hint_text=hint_text,
                evidence_count=count,
                examples=[f"{fname}: {old} → {new}"],
            ),
        )

    if format_count >= fmt_min and not _hint_already_addressed(
        existing_hints, _NUMBER_FORMAT_KEYWORD,
    ):
        candidates.append(
            HintCandidate(
                merchant_slug=merchant_slug,
                pattern_kind="number_format",
                signature="number_format:thousands_grouping",
                hint_text=(
                    "This merchant's receipts write amounts with a space or dot "
                    "as the THOUSANDS separator (e.g. '1 399,80' = 1399.80). Read "
                    "each amount as ONE number — never drop the leading thousands "
                    "group and never split a grouped number into quantity × price."
                ),
                evidence_count=format_count,
                examples=format_examples,
            ),
        )

    candidates.sort(key=lambda c: c.evidence_count, reverse=True)
    return candidates


def _field_hint_text(fname: str, old: str, new: str) -> str:
    """Render the per-field hint prose. Empty string skips the candidate."""
    if fname == "currency":
        return (
            f"This merchant's receipts are denominated in {new}, "
            f"not {old}. Use currency {new}."
        )
    if fname == "payment_method":
        return f"Receipts from this merchant are paid via {new}."
    if fname == "document_type":
        return f"This merchant issues a {new}, not a {old}."
    return ""
