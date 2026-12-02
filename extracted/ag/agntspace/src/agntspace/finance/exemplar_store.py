"""Correction → exemplar store — the few-shot half of finance self-learning.

``hint_learning.py`` learns CATEGORICAL extraction hints (currency,
payment_method, document_type, item-removal) and writes them as free-text
``merchant.extraction_hints``. The one error class it deliberately CANNOT
learn is the **merchant identity** correction — when extraction picks the
wrong party on a receipt (the buyer / "invoiced-to" / recipient) instead of
the seller. ``hint_learning`` treats ``merchant_raw`` as an identity field,
not a generalisable hint, and excludes it.

This module closes exactly that gap. It mines a per-merchant *exemplar* — a
distilled ``(misread-name → "that name is the buyer, find the seller")``
lesson — keyed on the **misread** merchant slug, so the lesson can be
injected the next time extraction picks that same wrong party. That keying
is the whole trick: you cannot key identity learning on the *correct*
merchant (you don't know it yet — that's what's wrong), so the evidence and
the injection both key on the name the model keeps getting wrong.

Same discipline as ``hint_learning.py``:

- **Pure functions + explicit Paths.** No engine/DB coupling — unit-tests
  without the ingest stack. The engine resolves store dirs from its
  ``VaultPaths`` and passes them in.
- **Suggest-only (Rule 21).** Mining NEVER writes an injectable exemplar.
  It writes a ``receipt-exemplar`` proposal to the unified /proposals inbox.
  Only an explicit user approval appends to the injectable ``approved/``
  store. Reject records a cooldown.
- **Conservative threshold + cooldown.** A pattern must recur
  ``min_occurrences`` times before it's proposed; a rejected pattern is
  cooled down so the user isn't re-pestered.
- **Bounded.** Per-merchant JSONL logs capped at the last N events; the
  approved store capped + oldest-pruned; prompt injection bounded by BOTH a
  count cap AND a cumulative-character cap (protects the vision token budget).
- **Never raises.** Every entry point swallows its own exceptions — a broken
  exemplar learner must never break ``correct_draft`` or an extraction.

Differentiator vs ``hint_learning``: exemplars learn the merchant-identity
(buyer-vs-seller) class hint_learning excludes, and the approved store is a
structured, injectable, prunable record (surfaced on the Finance Learning
dashboard) rather than an opaque free-text blob.
"""
from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from .types import TransactionDraft

log = logging.getLogger(__name__)


# ── Config ───────────────────────────────────────────────────────────

# arch:deterministic — degraded-mode fallback for a missing/broken skill
# config. The canonical knobs live in
# defaults/skills/finance/receipt-exemplars/config/exemplars.yaml.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — degraded-mode fallback; canonical knobs in receipt-exemplars/config/exemplars.yaml
    "enabled": True,
    "min_occurrences": 2,
    "cooldown_days": 30,
    "max_exemplars_per_prompt": 3,
    "max_exemplar_chars": 800,
    "max_exemplars_tracked": 50,
    "inject_on_first_pass": True,
    "misread_similarity": 0.62,
}

# arch:deterministic — the two error classes a merchant correction can belong
# to. Which one a correction IS gets decided by `classify_identity_error`; the
# threshold that decides it is strategy and lives in the skill YAML.
ERROR_WRONG_PARTY = "wrong_party"   # read a different party (the buyer) as the seller
ERROR_MISREAD = "misread"           # read the RIGHT party's name wrong (logo / OCR garble)

# arch:deterministic — the document_type value used when a draft carries none.
# Technical default key, not strategy.
_DEFAULT_DOC_TYPE = "receipt"


def resolve_config(skill_loader: Any) -> dict[str, Any]:
    """Resolve the exemplar config from the skill YAML, fail-open to defaults.

    Never raises — a broken loader / missing file / malformed YAML all
    return ``_FALLBACK_CONFIG``.
    """
    cfg = dict(_FALLBACK_CONFIG)
    if skill_loader is None:
        return cfg
    try:
        raw = skill_loader.load_skill_config_file(
            "receipt-exemplars", "exemplars.yaml",
        )
    except Exception:
        log.debug("exemplar config load failed", exc_info=True)
        return cfg
    if not isinstance(raw, dict):
        return cfg
    if "enabled" in raw:
        cfg["enabled"] = bool(raw["enabled"])
    if "inject_on_first_pass" in raw:
        cfg["inject_on_first_pass"] = bool(raw["inject_on_first_pass"])
    for key in (
        "min_occurrences", "cooldown_days", "max_exemplars_per_prompt",
        "max_exemplar_chars", "max_exemplars_tracked",
    ):
        if key in raw:
            try:
                v = int(raw[key])
                if v >= 1:
                    cfg[key] = v
            except (TypeError, ValueError):
                pass
    if "misread_similarity" in raw:
        try:
            v = float(raw["misread_similarity"])
            if 0.0 <= v <= 1.0:
                cfg["misread_similarity"] = v
        except (TypeError, ValueError):
            pass
    return cfg


# ── Normalisation helpers ────────────────────────────────────────────


def _norm(text: str) -> str:
    """Whitespace-collapsed lowercase form for cross-correction comparison."""
    return " ".join((text or "").strip().lower().split())


def _norm_desc(text: str) -> str:
    return _norm(text)


def classify_identity_error(
    wrong: str, correct: str, *, misread_similarity: float = 0.62,
) -> str:
    """Which KIND of merchant error a correction represents.

    Two corrections that look identical in the store have opposite causes, and
    teaching the wrong one is worse than teaching nothing:

    * ``wrong_party`` — extraction read a DIFFERENT party (the buyer /
      "Faktureras till" block) as the seller. The names are unrelated.
    * ``misread`` — extraction read the RIGHT party's name WRONG, typically off
      a stylized logo wordmark ("MARECO" → "Marin Meco AB"). The names are near
      neighbours because one is a corrupted reading of the other.

    Decided on normalised string similarity: a misread stays close to its
    source, a different legal entity does not. Measured separation on real
    corrections is wide (misreads ~0.75-0.86, distinct parties ~0.00-0.38), so
    the threshold sits in open space rather than on a boundary. Pure — never
    raises; an unusable pair falls back to ``wrong_party`` (the pre-existing
    behaviour).
    """
    try:
        a, b = _norm(wrong), _norm(correct)
        if not a or not b:
            return ERROR_WRONG_PARTY
        ratio = SequenceMatcher(None, a, b).ratio()
        return ERROR_MISREAD if ratio >= misread_similarity else ERROR_WRONG_PARTY
    except Exception:
        log.debug("classify_identity_error failed", exc_info=True)
        return ERROR_WRONG_PARTY


def _display_merchant(draft: TransactionDraft) -> str:
    """The human-facing merchant string on a draft (raw wins, slug fallback)."""
    raw = (getattr(draft, "merchant_raw", "") or "").strip()
    if raw:
        return raw
    return (getattr(draft, "merchant_slug", "") or "").strip()


def _doc_type(draft: TransactionDraft) -> str:
    dt = (getattr(draft, "document_type", "") or "").strip().lower()
    return dt or _DEFAULT_DOC_TYPE


# ── Facet mining (one correction → at most one identity facet) ────────


@dataclass(frozen=True, slots=True)
class IdentityFacet:
    """A single merchant-identity correction extracted from a before→after pair.

    ``key_slug`` is the BEFORE (misread) merchant slug — evidence + injection
    key on it so the lesson fires the next time extraction picks that same
    wrong party. ``signature`` is stable across repeats of the same misread.
    """

    key_slug: str
    doc_type: str
    signature: str
    wrong_name: str          # what extraction read as the merchant
    correct_name: str        # what the user corrected it to
    context: dict[str, Any]  # co-occurring currency change / items removed


def mine_identity_facet(
    before: TransactionDraft, after: TransactionDraft,
) -> IdentityFacet | None:
    """Detect a merchant-identity correction. None when the merchant is unchanged.

    A facet is produced only when BOTH the before merchant (the misread name,
    used as the key) and the after merchant (the correction) are non-empty AND
    differ. Co-occurring currency / item-removal context is captured for a
    richer lesson but does NOT change the signature (the identity fix is the
    recurring signal). Pure — no I/O. Never raises.
    """
    try:
        wrong = _display_merchant(before)
        correct = _display_merchant(after)
        before_slug = (getattr(before, "merchant_slug", "") or "").strip()
        # Require a usable key (the misread slug) + a real, different correction.
        if not before_slug or not wrong or not correct:
            return None
        if _norm(wrong) == _norm(correct):
            return None

        context: dict[str, Any] = {}
        old_cur = (getattr(before, "currency", "") or "").strip()
        new_cur = (getattr(after, "currency", "") or "").strip()
        if old_cur and new_cur and old_cur != new_cur:
            context["currency"] = {"from": old_cur, "to": new_cur}

        before_descs = {
            _norm_desc(it.description): it.description.strip()
            for it in getattr(before, "items", ()) or ()
            if _norm_desc(it.description)
        }
        after_descs = {
            _norm_desc(it.description)
            for it in getattr(after, "items", ()) or ()
            if _norm_desc(it.description)
        }
        removed = [before_descs[nd] for nd in before_descs if nd not in after_descs]
        if removed:
            context["items_removed"] = removed

        return IdentityFacet(
            key_slug=before_slug,
            doc_type=_doc_type(after),
            signature=f"merchant_identity:{_norm(wrong)}",
            wrong_name=wrong,
            correct_name=correct,
            context=context,
        )
    except Exception:
        log.debug("mine_identity_facet failed", exc_info=True)
        return None


# ── Evidence store (JSONL per key_slug) ──────────────────────────────


def _safe_name(slug: str) -> str:
    return "".join(c for c in (slug or "") if c.isalnum() or c in "-_") or "unknown"


def _evidence_file(evidence_dir: Path, key_slug: str) -> Path:
    return Path(evidence_dir) / f"{_safe_name(key_slug)}.jsonl"


def record_evidence(
    evidence_dir: Path,
    facet: IdentityFacet,
    *,
    when: str,
    cap: int = 50,
) -> None:
    """Append one identity-correction event to the per-key-slug JSONL log.

    Bounded — keeps only the most recent ``cap`` events. Never raises.
    """
    if not facet.key_slug:
        return
    try:
        edir = Path(evidence_dir)
        edir.mkdir(parents=True, exist_ok=True)
        path = _evidence_file(edir, facet.key_slug)
        event = {
            "when": when,
            "doc_type": facet.doc_type,
            "signature": facet.signature,
            "wrong_name": facet.wrong_name,
            "correct_name": facet.correct_name,
            "context": facet.context,
        }
        existing = load_evidence(edir, facet.key_slug)
        existing.append(event)
        if cap > 0 and len(existing) > cap:
            existing = existing[-cap:]
        tmp = path.with_suffix(".jsonl.tmp")
        tmp.write_text(
            "\n".join(json.dumps(e) for e in existing) + "\n", encoding="utf-8",
        )
        tmp.replace(path)
    except Exception:
        log.debug("record_evidence failed for %s", facet.key_slug, exc_info=True)


def load_evidence(evidence_dir: Path, key_slug: str) -> list[dict[str, Any]]:
    """Read the per-key-slug evidence log. Tolerates corrupt lines."""
    path = _evidence_file(Path(evidence_dir), key_slug)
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
        log.debug("load_evidence failed for %s", key_slug, exc_info=True)
    return out


# ── Analyzer (pure) ──────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class ExemplarCandidate:
    """A proposed injectable exemplar backed by repeated identity corrections."""

    exemplar_id: str
    key_slug: str
    doc_type: str
    signature: str
    wrong_name: str
    correct_examples: list[str]
    lesson: str
    evidence_count: int
    # Which error class the lesson was rendered for. Callers use it to word the
    # proposal honestly — a misread proposal must not claim "is a buyer".
    error_class: str = ERROR_WRONG_PARTY


def stable_exemplar_id(key_slug: str, doc_type: str, signature: str) -> str:
    """Deterministic id keyed on (key_slug, doc_type, signature).

    Re-mining the same recurring correction overwrites in place rather than
    accumulating. ``ex_<sha12>`` shape.
    """
    digest = hashlib.sha256(
        f"{key_slug}:{doc_type}:{signature}".encode(),
    ).hexdigest()[:12]
    return f"ex_{digest}"


def _render_lesson(
    wrong_name: str,
    correct_examples: list[str],
    context_currency: str,
    *,
    error_class: str = ERROR_WRONG_PARTY,
) -> str:
    """Deterministic lesson prose from the recurring correction.

    The lesson is the ONLY thing injected into an extraction prompt — keep it
    a single dense instruction. Mirrors ``hint_learning._field_hint_text``'s
    template style.

    Two templates, because the two error classes have OPPOSITE fixes. The
    buyer-vs-seller lesson sends the model to the logo; for a ``misread`` the
    logo is precisely what caused the error, so that lesson would teach a
    false cause AND point at the wrong evidence. See
    ``classify_identity_error``.
    """
    correct_hint = ""
    uniq = []
    for c in correct_examples:
        if c and c not in uniq:
            uniq.append(c)
    currency_hint = (
        f" Receipts here are denominated in {context_currency}." if context_currency else ""
    )

    if error_class == ERROR_MISREAD:
        if len(uniq) == 1:
            correct_hint = f" The name actually printed is '{uniq[0]}'."
        elif uniq:
            correct_hint = f" Previous correct readings: {', '.join(uniq[:3])}."
        return (
            f"'{wrong_name}' is a MISREADING of this seller's name, not a name "
            f"the document prints.{correct_hint} Do not read the seller's name "
            f"off the stylized logo — read the plain-text legal name in the "
            f"address block, the footer/terms sentence, or the org-/VAT-number "
            f"block, and confirm it against the e-mail and website domain. "
            f"Transcribe the characters as printed; do not normalise them into "
            f"a more familiar-looking word.{currency_hint}"
        )

    if len(uniq) == 1:
        correct_hint = f" The correct seller is '{uniq[0]}'."
    elif uniq:
        correct_hint = f" Previous correct sellers include: {', '.join(uniq[:3])}."
    return (
        f"The name '{wrong_name}' on this document is the BUYER / "
        f"invoiced-to party / recipient — NOT the seller. Do not extract it "
        f"as the merchant. Identify the actual seller (look near the logo, "
        f"store address, 'Säljare'/'Butik'/'Sold by', or the org-/VAT-number "
        f"block).{correct_hint}{currency_hint}"
    )


def analyze_evidence(
    events: list[dict[str, Any]],
    *,
    key_slug: str,
    min_occurrences: int,
    misread_similarity: float = 0.62,
) -> list[ExemplarCandidate]:
    """Detect recurring identity corrections → propose injectable exemplars.

    Groups events by ``(signature, doc_type)``; a group reaching
    ``min_occurrences`` becomes one candidate. Sorted by evidence_count desc.
    Pure — no I/O, no cooldown check (the caller applies cooldowns).
    """
    if min_occurrences < 1:
        min_occurrences = 1

    @dataclass
    class _Agg:
        count: int = 0
        wrong_name: str = ""
        correct: list[str] = field(default_factory=list)
        currency: str = ""

    groups: dict[tuple[str, str], _Agg] = {}
    for ev in events:
        if not isinstance(ev, dict):
            continue
        sig = str(ev.get("signature") or "").strip()
        if not sig.startswith("merchant_identity:"):
            continue
        dt = str(ev.get("doc_type") or _DEFAULT_DOC_TYPE).strip() or _DEFAULT_DOC_TYPE
        agg = groups.setdefault((sig, dt), _Agg())
        agg.count += 1
        if not agg.wrong_name:
            agg.wrong_name = str(ev.get("wrong_name") or "").strip()
        correct = str(ev.get("correct_name") or "").strip()
        if correct and correct not in agg.correct:
            agg.correct.append(correct)
        ctx = ev.get("context") or {}
        if isinstance(ctx, dict):
            cur = (ctx.get("currency") or {})
            if isinstance(cur, dict):
                to = str(cur.get("to") or "").strip()
                if to and not agg.currency:
                    agg.currency = to

    candidates: list[ExemplarCandidate] = []
    for (sig, dt), agg in groups.items():
        if agg.count < min_occurrences or not agg.wrong_name:
            continue
        # Classify against the FIRST correction — the recurring signal is one
        # misread name being corrected to one seller, so any element of
        # agg.correct answers "same party, different spelling?" identically.
        error_class = classify_identity_error(
            agg.wrong_name,
            agg.correct[0] if agg.correct else "",
            misread_similarity=misread_similarity,
        )
        candidates.append(
            ExemplarCandidate(
                exemplar_id=stable_exemplar_id(key_slug, dt, sig),
                key_slug=key_slug,
                doc_type=dt,
                signature=sig,
                wrong_name=agg.wrong_name,
                correct_examples=list(agg.correct),
                lesson=_render_lesson(
                    agg.wrong_name, agg.correct, agg.currency,
                    error_class=error_class,
                ),
                evidence_count=agg.count,
                error_class=error_class,
            ),
        )
    candidates.sort(key=lambda c: c.evidence_count, reverse=True)
    return candidates


# ── Approved store (injectable, JSONL per key_slug) ──────────────────


def _approved_file(approved_dir: Path, key_slug: str) -> Path:
    return Path(approved_dir) / f"{_safe_name(key_slug)}.jsonl"


def load_approved(approved_dir: Path, key_slug: str) -> list[dict[str, Any]]:
    """Read the per-key-slug approved exemplar list. Tolerates corrupt lines."""
    path = _approved_file(Path(approved_dir), key_slug)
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
            if isinstance(obj, dict) and obj.get("exemplar_id"):
                out.append(obj)
    except Exception:
        log.debug("load_approved failed for %s", key_slug, exc_info=True)
    return out


def append_approved(
    approved_dir: Path, exemplar: dict[str, Any], *, cap: int = 50,
) -> None:
    """Append (or replace by exemplar_id) one approved exemplar. Bounded + atomic.

    Re-approving the same ``exemplar_id`` overwrites in place. Oldest entries
    beyond ``cap`` are pruned. Never raises.
    """
    key_slug = str(exemplar.get("key_slug") or "").strip()
    eid = str(exemplar.get("exemplar_id") or "").strip()
    if not key_slug or not eid:
        return
    try:
        adir = Path(approved_dir)
        adir.mkdir(parents=True, exist_ok=True)
        path = _approved_file(adir, key_slug)
        existing = [e for e in load_approved(adir, key_slug) if e.get("exemplar_id") != eid]
        existing.append(exemplar)
        if cap > 0 and len(existing) > cap:
            existing = existing[-cap:]
        tmp = path.with_suffix(".jsonl.tmp")
        tmp.write_text(
            "\n".join(json.dumps(e) for e in existing) + "\n", encoding="utf-8",
        )
        tmp.replace(path)
    except Exception:
        log.debug("append_approved failed for %s", key_slug, exc_info=True)


def prune_approved(approved_dir: Path, key_slug: str, exemplar_id: str) -> bool:
    """Remove one approved exemplar by id. Returns True iff something changed."""
    try:
        adir = Path(approved_dir)
        existing = load_approved(adir, key_slug)
        kept = [e for e in existing if e.get("exemplar_id") != exemplar_id]
        if len(kept) == len(existing):
            return False
        path = _approved_file(adir, key_slug)
        if kept:
            tmp = path.with_suffix(".jsonl.tmp")
            tmp.write_text(
                "\n".join(json.dumps(e) for e in kept) + "\n", encoding="utf-8",
            )
            tmp.replace(path)
        elif path.is_file():
            path.unlink()
        return True
    except Exception:
        log.debug("prune_approved failed for %s/%s", key_slug, exemplar_id, exc_info=True)
        return False


def list_all_approved(approved_dir: Path) -> list[dict[str, Any]]:
    """Every approved exemplar across all merchants (for the dashboard)."""
    adir = Path(approved_dir)
    if not adir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for f in sorted(adir.glob("*.jsonl")):
        slug = f.stem
        out.extend(load_approved(adir, slug))
    return out


# ── Selection + prompt rendering ─────────────────────────────────────


def select_for_injection(
    approved: list[dict[str, Any]],
    *,
    doc_type: str = "",
    max_exemplars: int = 3,
    max_chars: int = 800,
) -> list[str]:
    """Pick the lesson strings to inject, bounded by count AND cumulative chars.

    Ranks by ``evidence_count`` desc then ``last_seen`` desc. Prefers exemplars
    matching ``doc_type`` but falls through to all when none match. Pure.
    """
    if not approved:
        return []
    want = (doc_type or "").strip().lower()
    pool = [e for e in approved if want and str(e.get("doc_type", "")).lower() == want]
    if not pool:
        pool = list(approved)
    pool.sort(
        key=lambda e: (int(e.get("evidence_count", 0) or 0), str(e.get("last_seen", ""))),
        reverse=True,
    )
    out: list[str] = []
    used = 0
    for e in pool:
        if len(out) >= max(1, max_exemplars):
            break
        lesson = str(e.get("lesson") or "").strip()
        if not lesson:
            continue
        if max_chars > 0 and used + len(lesson) > max_chars and out:
            break
        out.append(lesson)
        used += len(lesson)
    return out


def select_for_injection_by_text(
    approved: list[dict[str, Any]],
    text: str,
    *,
    max_exemplars: int = 3,
    max_chars: int = 800,
) -> list[str]:
    """First-pass selection: pick lessons whose misread name appears in ``text``.

    Used when the merchant isn't resolved yet (the very first extraction pass)
    — the only signal available is the raw OCR / PDF text. Conservative: an
    exemplar is eligible only when its normalised ``wrong_name`` is a substring
    of the normalised text, so a lesson is pre-empted exactly when the document
    actually shows the party we keep misreading. Bounded like
    ``select_for_injection``. Pure.
    """
    if not approved or not text:
        return []
    norm_text = _norm(text)
    matched = [
        e for e in approved
        if (wn := _norm(str(e.get("wrong_name", "")))) and wn in norm_text
    ]
    return select_for_injection(
        matched, doc_type="", max_exemplars=max_exemplars, max_chars=max_chars,
    )


def render_injection_block(lessons: list[str]) -> str:
    """Render approved exemplar lessons as a prompt block. Empty → empty string."""
    if not lessons:
        return ""
    body = "\n".join(f"- {lsn}" for lsn in lessons)
    return (
        "LEARNED FROM YOUR PAST CORRECTIONS (apply these to THIS receipt — "
        "they override generic assumptions):\n"
        f"{body}\n\n"
    )


# ── Cooldown (rejected patterns) ─────────────────────────────────────


def record_rejection(
    cooldown_path: Path, key_slug: str, signature: str, *, days: int, now: str | None = None,
) -> None:
    """Record that the user rejected a (key_slug, signature) exemplar pattern.

    Stored as ``{"<slug>::<signature>": "<expiry-iso>"}``. Never raises.
    """
    try:
        path = Path(cooldown_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = _load_cooldowns(path)
        base = _parse_iso(now) if now else datetime.now(UTC)
        expiry = base + timedelta(days=max(1, int(days)))
        data[_cooldown_key(key_slug, signature)] = expiry.strftime("%Y-%m-%dT%H:%M:%SZ")
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)
    except Exception:
        log.debug("record_rejection failed for %s/%s", key_slug, signature, exc_info=True)


def is_rejected(
    cooldown_path: Path, key_slug: str, signature: str, *, now: str | None = None,
) -> bool:
    """True iff the (key_slug, signature) pattern is under an active cooldown."""
    try:
        data = _load_cooldowns(Path(cooldown_path))
    except Exception:
        return False
    expiry_iso = data.get(_cooldown_key(key_slug, signature))
    if not expiry_iso:
        return False
    try:
        expiry = _parse_iso(expiry_iso)
    except Exception:
        return False
    current = _parse_iso(now) if now else datetime.now(UTC)
    return current < expiry


def _cooldown_key(key_slug: str, signature: str) -> str:
    return f"{key_slug}::{signature}"


def _load_cooldowns(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _parse_iso(value: str) -> datetime:
    s = str(value).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt
