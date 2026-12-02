"""Hand-made marks on a receipt row — the arithmetic, the question, the effects.

A receipt is paper, and people draw on it. A pen line through a row is the
strongest human signal on the document and it says something the print does
not — most often "I returned this".

The 2026-07-03 BAUHAUS receipt is the motivating case, and it shows why this
needs a substrate rather than a heuristic. Row 2 (``ÖLJETTER 10X21MM 25 —
119,00``) is struck through by hand. The printed total (476,95) INCLUDES it and
the card was charged all of it, so the strike was added afterwards. The vision
pass extracted the row as an ordinary line item; because ``129.00 + 119.00 +
169.00 + 59.95 = 476.95`` still reconciled, **no flag fired** and the draft
looked clean enough to approve. That happened twice, across two separate photos
of the same purchase. The information didn't survive to anywhere it could be
noticed.

The division of labour is load-bearing and this module owns the middle of it:

1. The vision pass RECORDS the mark (``LineItem.annotation``) — never
   interprets it. A struck row can mean returned, refunded, voided, or ticked
   off; the paper doesn't say, so a guess would fabricate (Rule 16).
2. **This module COMPUTES what the receipt's own numbers prove** — whether the
   printed total includes the annotated row. Deterministic; no model involved.
3. The USER decides what the mark means. Question + options come from
   ``finance/item-annotation-resolve/config/options.yaml`` (Rule 12).
4. **This module EXECUTES the chosen effect**, deterministically.

Kept free of ``ingest`` imports (it imports only ``types`` + stdlib, the
``vat.py`` pattern) so ``ingest`` can call it without a circular import.
Tolerance is passed IN by the caller for the same reason.

Purity is deliberate: ``resolve`` returns the new draft plus a *declarative*
list of follow-ups, and never writes a file, an open loop, or an event itself.
That keeps the money math exhaustively testable without a vault.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from typing import Any

from agntspace.finance.types import LineItem, TransactionDraft

# ── Arithmetic verdicts ──
# What the receipt's OWN numbers prove about an annotated row. Never a guess:
# every value here is derived from the printed figures.
VERDICT_INCLUDES = "total_includes_item"   # printed total counts this row — the money was charged
VERDICT_EXCLUDES = "total_excludes_item"   # printed total already leaves it out
VERDICT_UNKNOWN = "unknown"                # rows reconcile neither way — the paper must be checked

# ── Effects ──
# The deterministic primitives an option may name. The loader REJECTS an option
# whose effect isn't here rather than silently ignoring it — a typo in the YAML
# must fail loudly, not drop a choice out of the user's menu (Rule 12/21).
EFFECT_KEEP_ITEM = "keep_item"
EFFECT_FLAG_FOLLOWUP = "flag_for_followup"
EFFECT_RETURNED_KEEP_TOTAL = "mark_returned_keep_total"
EFFECT_EXCLUDE_FROM_SPEND = "exclude_from_spend"
EFFECT_REMOVE_KEEP_TOTAL = "remove_item_keep_total"

KNOWN_EFFECTS = frozenset({
    EFFECT_KEEP_ITEM,
    EFFECT_FLAG_FOLLOWUP,
    EFFECT_RETURNED_KEEP_TOTAL,
    EFFECT_EXCLUDE_FROM_SPEND,
    EFFECT_REMOVE_KEEP_TOTAL,
})

# Audit flags this module contributes.
FLAG_NEEDS_DECISION = "annotated_item_needs_decision"
FLAG_UNKNOWN_KIND = "unknown_annotation_kind"
FLAG_TAX_NOT_RECOMPUTED = "tax_not_recomputed_after_exclusion"

_SKILL = "item-annotation-resolve"
_CONFIG_FILE = "options.yaml"


@dataclass(frozen=True, slots=True)
class FollowUp:
    """A reminder the caller should raise. Declarative on purpose — this module
    computes money, it does not reach into the open-loop engine."""

    kind: str          # "refund_expected" | "review_item"
    text: str
    due_days: int = 0


@dataclass(frozen=True, slots=True)
class AnnotationOption:
    option_id: str
    label: str
    description: str
    effect: str
    i18n_key: str = ""


@dataclass(frozen=True, slots=True)
class AnnotationQuestion:
    """One unresolved mark, everything the user needs to answer it."""

    item_id: str
    description: str
    amount: str
    currency: str
    annotation: str
    annotation_note: str
    question: str
    evidence: str            # what the receipt's arithmetic proves, in words
    verdict: str             # VERDICT_* — the machine-readable form of `evidence`
    known_kind: bool
    options: tuple[AnnotationOption, ...]


@dataclass(frozen=True, slots=True)
class ResolutionOutcome:
    draft: TransactionDraft
    effect: str
    summary: str
    follow_ups: tuple[FollowUp, ...] = ()
    flags_added: tuple[str, ...] = ()


# ────────────────────────────── arithmetic ──────────────────────────────


def reconcile_gap_for_sum(items_sum: Decimal, draft: TransactionDraft) -> Decimal | None:
    """Smallest ``|items_sum − target|`` across the US / EU / subtotal conventions.

    THE single definition of "do these line items add up". Two receipt
    conventions exist in the wild and we can't know which a merchant uses
    without per-merchant config, so we try both and take the best fit:

      US-style: line items are EX-VAT; tax is additive.
                sum − discount + tax + tip + rounding = total
      EU-style: line items are INC-VAT; the tax line is informational.
                sum − discount + tip + rounding = total

    ``None`` when it can't be computed (no total, parse failure).
    """
    try:
        tax = Decimal(draft.tax or "0")
        disc = Decimal(draft.discount_total or "0")
        tip = Decimal(draft.tip or "0")
        rnd = Decimal(draft.rounding or "0")  # signed öre/cash rounding
        total = Decimal(draft.total)
        diffs = [
            abs((items_sum - disc + tax + tip + rnd) - total),  # US: items pre-tax
            abs((items_sum - disc + tip + rnd) - total),        # EU: items inc-tax
        ]
        # subtotal is the pre-tax net — rounding applies to the final total,
        # not the subtotal, so it is NOT part of this comparison.
        if draft.subtotal and draft.subtotal.strip():
            diffs.append(abs((items_sum - disc + tip) - Decimal(draft.subtotal)))
        return min(diffs)
    except (InvalidOperation, ArithmeticError, ValueError):
        return None


def line_items_reconcile_gap(draft: TransactionDraft) -> Decimal | None:
    """``reconcile_gap_for_sum`` over the draft's whole item list."""
    if not draft.items or draft.total == "0.00":
        return None
    try:
        items_sum = sum(Decimal(it.amount) for it in draft.items)
    except (InvalidOperation, ArithmeticError, ValueError):
        return None
    return reconcile_gap_for_sum(Decimal(items_sum), draft)


def arithmetic_verdict(
    draft: TransactionDraft,
    item: LineItem,
    *,
    tolerance: Decimal,
) -> str:
    """Does the printed total include ``item``? Proved from the printed figures.

    This is the fact that makes the user's choice an informed one, and it is
    what stops us offering "cancelled at the till" for a row the total
    demonstrably charged.

    ``VERDICT_INCLUDES`` wins ties: when the row is 0.00 both sums reconcile
    identically, and "the total counts this row" is then the truthful reading.
    """
    if draft.total == "0.00" or not draft.items:
        return VERDICT_UNKNOWN
    try:
        all_sum = Decimal(sum(Decimal(it.amount) for it in draft.items))
        without_sum = Decimal(
            sum(Decimal(it.amount) for it in draft.items if it.item_id != item.item_id),
        )
    except (InvalidOperation, ArithmeticError, ValueError):
        return VERDICT_UNKNOWN

    gap_all = reconcile_gap_for_sum(all_sum, draft)
    gap_without = reconcile_gap_for_sum(without_sum, draft)
    includes = gap_all is not None and gap_all <= tolerance
    excludes = gap_without is not None and gap_without <= tolerance

    if includes:
        return VERDICT_INCLUDES
    if excludes:
        return VERDICT_EXCLUDES
    return VERDICT_UNKNOWN


def _convention(draft: TransactionDraft, *, tolerance: Decimal) -> str | None:
    """``"eu"`` (items inc-VAT) / ``"us"`` (items pre-tax) / ``None`` if neither
    reconciles. Needed to remove a row's VAT correctly — the two conventions
    subtract different amounts from the total."""
    try:
        items_sum = Decimal(sum(Decimal(it.amount) for it in draft.items))
        tax = Decimal(draft.tax or "0")
        disc = Decimal(draft.discount_total or "0")
        tip = Decimal(draft.tip or "0")
        rnd = Decimal(draft.rounding or "0")
        total = Decimal(draft.total)
    except (InvalidOperation, ArithmeticError, ValueError):
        return None
    if abs((items_sum - disc + tip + rnd) - total) <= tolerance:
        return "eu"
    if abs((items_sum - disc + tax + tip + rnd) - total) <= tolerance:
        return "us"
    return None


def _quantum(sample: str) -> Decimal:
    """The rounding step implied by how the receipt printed its money — "476.95"
    → 0.01, "1500" → 1. Derived from the document rather than assumed, so
    zero-minor currencies (JPY) don't acquire phantom decimals."""
    try:
        exp = Decimal(sample).as_tuple().exponent
    except (InvalidOperation, ValueError):
        return Decimal("0.01")
    if not isinstance(exp, int) or exp >= 0:
        return Decimal(1)
    return Decimal(1).scaleb(exp)


def _item_vat_rate(draft: TransactionDraft, item: LineItem) -> Decimal | None:
    """The row's VAT rate, ONLY when provable. ``None`` means "don't compute" —
    never a fallback guess, because an invented VAT number is exactly the kind
    of confident lie Rule 16/20 exist to prevent."""
    if item.tax_rate and item.tax_rate.strip():
        try:
            return Decimal(item.tax_rate.strip().rstrip("%"))
        except (InvalidOperation, ValueError):
            return None
    # A single printed bracket applies unambiguously to every row.
    rates = {tl.rate.strip() for tl in draft.tax_breakdown if tl.rate and tl.rate.strip()}
    if len(rates) == 1:
        try:
            return Decimal(rates.pop().rstrip("%"))
        except (InvalidOperation, ValueError):
            return None
    # Mixed brackets with no per-line rate: unknowable. Say so.
    return None


# ────────────────────────────── config ──────────────────────────────


def _normalize_kind(raw: str) -> str:
    return (raw or "").strip().lower().replace("-", "_").replace(" ", "_")


# What an LLM writes when it means "no mark on this row". Without this, a model
# that dutifully answers "none" turns EVERY clean row into a question and the
# feature becomes unusable noise — which is how a safety net gets switched off.
_EMPTY_SENTINELS = frozenset({  # arch:deterministic — null-ish JSON sentinels from model output, the same job as stripping thousands separators in _normalize_amount; the DOMAIN vocabulary (what marks exist, what they mean) lives in item-annotation-resolve/config/options.yaml
    "", "none", "null", "nil", "na", "n/a", "no", "false", "0",
    "clean", "empty", "nothing", "-", "--",
})

# A model that says `"annotation": true` has told us a mark EXISTS but not which
# one. That is real information and must not be discarded — it becomes an
# unknown kind, which still asks the user via `default_options` (Rule 21).
UNSPECIFIED_KIND = "unspecified"


def normalize_annotation_kind(raw: Any) -> str:
    """Model output → a kind, or ``""`` for a clean row.

    Never raises; never invents. An unrecognised non-empty value is passed
    through as-is so it can reach the user as an unknown kind rather than
    being quietly dropped.
    """
    if raw is None or raw is False:
        return ""
    if raw is True:
        return UNSPECIFIED_KIND
    # Checked BEFORE normalization as well as after: _normalize_kind maps "-"
    # to "_", which would smuggle a dash sentinel past the filter and mint a
    # phantom question on a clean row.
    text = str(raw).strip().lower()
    if text in _EMPTY_SENTINELS:
        return ""
    kind = _normalize_kind(text)
    if kind in _EMPTY_SENTINELS:
        return ""
    return kind


def load_options(skill_loader: Any) -> dict:
    """Read the interpretation spec. Fail-CLOSED to ``{}``.

    Deliberately NOT fail-open to a Python default option set: silently
    substituting hardcoded strategy for missing YAML is the Rule-12 violation
    this whole substrate exists to avoid. With no spec we still raise the
    ``needs_decision`` flag (so the row can never be silently approved) — we
    just can't offer options until the skill is readable.
    """
    if skill_loader is None:
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(_SKILL, _CONFIG_FILE)
    except Exception:
        return {}
    return cfg if isinstance(cfg, dict) else {}


def _parse_options(raw: Any, verdict: str | None) -> tuple[AnnotationOption, ...]:
    """Build the offered set, gated by what the arithmetic proved.

    ``verdict=None`` means "don't gate" — used when LOOKING UP an option the
    user already picked, as opposed to deciding what to OFFER.

    An option naming an unknown effect is DROPPED — the engine cannot honour a
    promise it can't execute, and offering a button that does nothing is worse
    than not offering it.
    """
    out: list[AnnotationOption] = []
    if not isinstance(raw, list):
        return ()
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        effect = str(entry.get("effect") or "").strip()
        option_id = str(entry.get("id") or "").strip()
        if not option_id or effect not in KNOWN_EFFECTS:
            continue
        applies = entry.get("applies_when")
        if verdict is not None and isinstance(applies, list) and applies and verdict not in applies:
            continue
        out.append(
            AnnotationOption(
                option_id=option_id,
                label=str(entry.get("label") or option_id),
                description=str(entry.get("description") or "").strip(),
                effect=effect,
                i18n_key=str(entry.get("i18n_key") or ""),
            ),
        )
    return tuple(out)


def _evidence_text(cfg: dict, verdict: str, draft: TransactionDraft, item: LineItem) -> str:
    messages = cfg.get("evidence_messages")
    template = ""
    if isinstance(messages, dict):
        template = str(messages.get(verdict) or "")
    if not template:
        return ""
    try:
        item_sum = str(sum(Decimal(it.amount) for it in draft.items))
    except (InvalidOperation, ArithmeticError, ValueError):
        item_sum = ""
    try:
        return template.format(
            item_sum=item_sum,
            total=draft.total,
            amount=item.amount,
            currency=draft.currency,
            description=item.description,
        )
    except (KeyError, IndexError, ValueError):
        # A typo'd placeholder must not take the question down with it.
        return template


def blocks_approval(cfg: dict) -> bool:
    value = cfg.get("block_approval_until_resolved")
    return True if value is None else bool(value)


# ────────────────────────────── questions ──────────────────────────────


def open_questions(
    draft: TransactionDraft,
    cfg: dict,
    *,
    tolerance: Decimal,
) -> tuple[AnnotationQuestion, ...]:
    """Every annotated row still awaiting the user's word."""
    kinds = cfg.get("kinds") if isinstance(cfg.get("kinds"), dict) else {}
    fallback = cfg.get("default_options") if isinstance(cfg.get("default_options"), dict) else {}

    questions: list[AnnotationQuestion] = []
    for item in draft.items:
        if not item.annotation or item.annotation_resolution:
            continue
        kind = _normalize_kind(item.annotation)
        spec = kinds.get(kind) if isinstance(kinds.get(kind), dict) else None
        known = spec is not None
        source = spec if known else fallback
        verdict = arithmetic_verdict(draft, item, tolerance=tolerance)
        questions.append(
            AnnotationQuestion(
                item_id=item.item_id,
                description=item.description,
                amount=item.amount,
                currency=draft.currency,
                annotation=kind,
                annotation_note=item.annotation_note,
                question=str((source or {}).get("question") or "").strip(),
                evidence=_evidence_text(cfg, verdict, draft, item),
                verdict=verdict,
                known_kind=known,
                options=_parse_options((source or {}).get("options"), verdict),
            ),
        )
    return tuple(questions)


def audit_flags(draft: TransactionDraft) -> list[str]:
    """Flags for unresolved marks. Pure bookkeeping over the draft — no config,
    so ``_validate`` keeps working when the skill YAML is unreadable."""
    flags: list[str] = []
    for item in draft.items:
        if item.annotation and not item.annotation_resolution:
            flags.append(f"{FLAG_NEEDS_DECISION}:{item.item_id}")
    return flags


def find_option(cfg: dict, item: LineItem, option_id: str) -> AnnotationOption | None:
    """Look up a chosen option. Not gated by ``applies_when``: gating decides
    what to OFFER, and re-gating on apply would reject a choice the user was
    legitimately shown if the arithmetic shifted underneath it."""
    kinds = cfg.get("kinds") if isinstance(cfg.get("kinds"), dict) else {}
    fallback = cfg.get("default_options") if isinstance(cfg.get("default_options"), dict) else {}
    kind = _normalize_kind(item.annotation)
    spec = kinds.get(kind) if isinstance(kinds.get(kind), dict) else fallback
    for opt in _parse_options((spec or {}).get("options"), verdict=None):
        if opt.option_id == option_id:
            return opt
    return None


# ────────────────────────────── effects ──────────────────────────────


def _replace_item(draft: TransactionDraft, item_id: str, **changes: Any) -> TransactionDraft:
    items = tuple(
        replace(it, **changes) if it.item_id == item_id else it for it in draft.items
    )
    return replace(draft, items=items)


def _drop_item(draft: TransactionDraft, item_id: str) -> TransactionDraft:
    return replace(
        draft, items=tuple(it for it in draft.items if it.item_id != item_id),
    )


def resolve(
    draft: TransactionDraft,
    item_id: str,
    option: AnnotationOption,
    *,
    tolerance: Decimal,
    refund_expected_days: int = 30,
) -> ResolutionOutcome:
    """Apply the user's answer. Deterministic; the option's ``effect`` is the
    whole decision. Raises ``ValueError`` for an unknown item — a resolution
    aimed at a row that isn't there is a bug, not something to swallow.
    """
    item = next((it for it in draft.items if it.item_id == item_id), None)
    if item is None:
        raise ValueError(f"no line item {item_id!r} on draft {draft.draft_id!r}")

    effect = option.effect
    money = f"{item.amount} {draft.currency}".strip()
    label = item.description or item_id

    if effect == EFFECT_KEEP_ITEM:
        return ResolutionOutcome(
            draft=_replace_item(draft, item_id, annotation_resolution=option.option_id),
            effect=effect,
            summary=f"Kept “{label}” ({money}) as purchased.",
        )

    if effect == EFFECT_FLAG_FOLLOWUP:
        return ResolutionOutcome(
            draft=_replace_item(draft, item_id, annotation_resolution=option.option_id),
            effect=effect,
            summary=f"Kept “{label}” ({money}) as purchased, and raised a reminder.",
            follow_ups=(
                FollowUp(
                    kind="review_item",
                    text=f"Follow up on “{label}” ({money}) from {draft.merchant_raw} on {draft.txn_date}",
                ),
            ),
        )

    if effect == EFFECT_RETURNED_KEEP_TOTAL:
        # The total stays equal to what the card was charged so the ledger
        # still reconciles against the bank. The refund is a separate event —
        # tracked, not assumed, so it cannot be quietly forgotten.
        return ResolutionOutcome(
            draft=_replace_item(draft, item_id, annotation_resolution=option.option_id),
            effect=effect,
            summary=(
                f"Marked “{label}” ({money}) returned. Transaction stays at "
                f"{draft.total} {draft.currency} (what was charged); expecting a refund."
            ),
            follow_ups=(
                FollowUp(
                    kind="refund_expected",
                    text=(
                        f"Refund expected: “{label}” ({money}) returned to "
                        f"{draft.merchant_raw} — purchased {draft.txn_date}"
                    ),
                    due_days=refund_expected_days,
                ),
            ),
        )

    if effect == EFFECT_REMOVE_KEEP_TOTAL:
        # The row was never in the total; dropping it makes the sum reconcile.
        return ResolutionOutcome(
            draft=_drop_item(draft, item_id),
            effect=effect,
            summary=f"Removed “{label}” ({money}) — it was never charged. Total unchanged.",
        )

    if effect == EFFECT_EXCLUDE_FROM_SPEND:
        return _exclude_from_spend(draft, item, option, tolerance=tolerance)

    raise ValueError(f"unknown effect {effect!r} on option {option.option_id!r}")


def _exclude_from_spend(
    draft: TransactionDraft,
    item: LineItem,
    option: AnnotationOption,
    *,
    tolerance: Decimal,
) -> ResolutionOutcome:
    """Drop the row AND reduce the total by it.

    The VAT is the sharp edge. Removing 119.00 from a 25%-inc-VAT Swedish
    receipt must also remove 23.80 of MOMS — but only when the rate is
    *provable*. On a mixed-rate receipt with no per-line rate it is genuinely
    unknowable, and inventing a plausible number there would be the exact
    confident lie Rule 16/20 forbid. So: recompute when provable, otherwise
    leave tax alone and FLAG it, loudly, for the user to settle.
    """
    quantum = _quantum(draft.total)
    flags: list[str] = []
    try:
        amount = Decimal(item.amount)
        total = Decimal(draft.total)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(
            f"line item {item.item_id!r} has an unusable amount",
        ) from exc

    convention = _convention(draft, tolerance=tolerance)
    rate = _item_vat_rate(draft, item)
    tax = Decimal(draft.tax or "0")

    new_tax: Decimal | None = None
    removed_vat = Decimal(0)
    if rate is not None and convention == "eu" and rate >= 0:
        # Items are VAT-inclusive: the row carries rate/(100+rate) of itself.
        removed_vat = (amount * rate / (Decimal(100) + rate)).quantize(quantum)
        new_total = (total - amount).quantize(quantum)
        new_tax = (tax - removed_vat).quantize(quantum)
    elif rate is not None and convention == "us" and rate >= 0:
        # Items are pre-tax: the total loses the row AND the tax charged on it.
        removed_vat = (amount * rate / Decimal(100)).quantize(quantum)
        new_total = (total - amount - removed_vat).quantize(quantum)
        new_tax = (tax - removed_vat).quantize(quantum)
    else:
        # Can't prove the VAT. Reduce the total by the row and say so.
        new_total = (total - amount).quantize(quantum)
        flags.append(FLAG_TAX_NOT_RECOMPUTED)

    updated = _drop_item(draft, item.item_id)
    changes: dict[str, Any] = {"total": str(new_total)}
    if new_tax is not None:
        changes["tax"] = str(new_tax)
        # A single printed bracket must follow the tax it summarises, or the
        # VAT cross-check contradicts the number we just wrote.
        if len(draft.tax_breakdown) == 1:
            bracket = draft.tax_breakdown[0]
            base = ""
            if bracket.taxable_base and bracket.taxable_base.strip():
                try:
                    base = str(
                        (Decimal(bracket.taxable_base) - (amount - removed_vat)).quantize(quantum),
                    )
                except (InvalidOperation, ValueError):
                    base = bracket.taxable_base
            changes["tax_breakdown"] = (
                replace(bracket, amount=str(new_tax), taxable_base=base),
            )
        elif len(draft.tax_breakdown) > 1:
            # Mixed brackets: we know the row's rate but not how the merchant
            # apportioned the rest. Don't rewrite what we can't derive.
            flags.append(FLAG_TAX_NOT_RECOMPUTED)
        if draft.subtotal and draft.subtotal.strip():
            changes["subtotal"] = str((new_total - new_tax).quantize(quantum))

    updated = replace(updated, **changes)
    if flags:
        updated = replace(
            updated,
            audit_flags=tuple(dict.fromkeys((*updated.audit_flags, *flags))),
        )

    money = f"{item.amount} {draft.currency}".strip()
    label = item.description or item.item_id
    if new_tax is not None:
        detail = f"Total {draft.total} → {new_total} {draft.currency}, VAT {draft.tax} → {new_tax}."
    else:
        detail = (
            f"Total {draft.total} → {new_total} {draft.currency}. VAT left at {draft.tax} — "
            "the rate for this row isn't printed, so I won't invent one; check it."
        )
    return ResolutionOutcome(
        draft=updated,
        effect=EFFECT_EXCLUDE_FROM_SPEND,
        summary=f"Removed “{label}” ({money}) from the transaction. {detail}",
        flags_added=tuple(flags),
    )
