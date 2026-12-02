"""Recognise an EXISTING merchant's name inside free text.

An import can leave a transaction with no merchant while the line-item
description names the seller anyway. On this vault the import's source
(a personal Access database) marks 2,366 of 5,440 transactions
``_Unspecified`` — the merchant was never recorded there — yet 54 of the
survivors say ``Apple.com iCloud prenumeration`` and five say
``McAfee LiveSafe``. Reading a seller out of text the user wrote is
grounded evidence. Inventing one is not (Rule 16), so **the vocabulary is
built only from merchants that already exist in the ledger** — this module
can promote a name to a slug, never mint a vendor.

The line it must not cross is manufacturer-vs-seller. A description reading
``BOSCH DAMMSUGARPÅSAR`` names who MADE the thing; it was bought at Bauhaus.
That is why a match here is a *suggestion* carrying its own evidence string,
scored below an exact same-item history match, and never auto-applied
without the user seeing which name was recognised.

Pure + synchronous: the ledger fetch lives in the caller.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Any

log = logging.getLogger(__name__)

__all__ = [
    "build_name_index",
    "fold_text",
    "match_in_text",
    "resolve_config",
    "strip_corporate_suffix",
]

_SKILL = "merchant-resolve"
_CONFIG_FILE = "matching.yaml"

# Fail-open defaults. A vault whose skill folder is missing still gets
# sane matching rather than a crash or a silently disabled signal.
_FALLBACK_CONFIG: dict[str, Any] = {
    "corporate_suffixes": (
        "ab", "hb", "kb", "ag", "aps", "as", "a/s", "bv", "nv", "oy", "oyj",
        "gmbh", "inc", "inc.", "llc", "ltd", "limited", "plc", "sa", "sarl",
        "srl", "spa", "pbc", "co", "corp", "corporation", "company", "group",
        "holding", "holdings",
    ),
    "min_name_length": 4,
    "stopword_names": (),
    "confidence": 0.72,
    "multiword_bonus": 0.12,
}

_NON_WORD = re.compile(r"[^\w]+", re.UNICODE)
_ASCII_ALNUM = re.compile(r"[a-z0-9]")


def resolve_config(skill_loader: Any) -> dict[str, Any]:
    """Load `matching.yaml`, fail-open to :data:`_FALLBACK_CONFIG`.

    Never raises: a missing loader, absent file or malformed YAML all fall
    back. A recognition signal that dies because a config file moved is
    worse than one tuned slightly wrong.
    """
    cfg = dict(_FALLBACK_CONFIG)
    if skill_loader is None:
        return cfg
    try:
        raw = skill_loader.load_skill_config_file(_SKILL, _CONFIG_FILE)
    except Exception:
        log.debug("merchant-resolve matching config load failed", exc_info=True)
        return cfg
    if not isinstance(raw, dict):
        return cfg
    for key in ("corporate_suffixes", "stopword_names"):
        val = raw.get(key)
        if isinstance(val, list):
            cfg[key] = tuple(str(v).strip().lower() for v in val if str(v).strip())
    if "min_name_length" in raw:
        try:
            n = int(raw["min_name_length"])
            if n >= 2:
                cfg["min_name_length"] = n
        except (TypeError, ValueError):
            pass
    for key in ("confidence", "multiword_bonus"):
        if key in raw:
            try:
                f = float(raw[key])
                if 0.0 <= f <= 1.0:
                    cfg[key] = f
            except (TypeError, ValueError):
                pass
    return cfg


def fold_text(text: Any) -> str:
    """Lowercase, strip accents, reduce punctuation to single spaces.

    Accents FOLD rather than drop (the shared-slug rule): "Granngården"
    and "Granngarden" must match.

    Combining marks are dropped **only when the base they modify is ASCII**.
    Blanket removal is wrong outside Latin and silently changes the word:
    NFKD decomposes ゾ (U+30BE) into ソ + a combining dakuten, so stripping
    every mark rewrites アマゾン as アマソン — a different name, matching
    nothing, with no error to notice. Non-Latin text is recomposed intact
    and matches by substring instead of by word, since those scripts do not
    delimit words with spaces.
    """
    s = unicodedata.normalize("NFKD", str(text or "").lower())
    kept: list[str] = []
    for ch in s:
        if unicodedata.combining(ch) and kept and kept[-1].isascii():
            continue
        kept.append(ch)
    s = unicodedata.normalize("NFC", "".join(kept))
    return " ".join(_NON_WORD.sub(" ", s).split())


def strip_corporate_suffix(folded: str, suffixes: tuple[str, ...]) -> str:
    """Drop ONE trailing legal-form token, when something remains.

    Conservative on purpose. "apple inc" → "apple", "vattenfall ab" →
    "vattenfall", but "ab" alone stays "ab" (stripping it leaves nothing to
    match) and a leading form is untouched, so "ab volvo" keeps both words.
    Only one suffix is removed: chaining would eat real names token by token.
    """
    parts = folded.split()
    if len(parts) < 2:
        return folded
    if parts[-1] in suffixes:
        return " ".join(parts[:-1])
    return folded


def build_name_index(
    merchants: list[dict[str, Any]], cfg: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Map every recognisable folded form of an existing merchant to its slug.

    ``merchants`` are rows carrying ``merchant_slug``, ``canonical_name`` and
    an ``aliases`` list. Forms indexed per merchant: the canonical name, that
    name minus its legal-form suffix, the slug with hyphens as spaces, and
    every alias (each also suffix-stripped).

    Forms shorter than ``min_name_length``, pure stopwords, and forms already
    claimed by a DIFFERENT merchant are dropped — an ambiguous name resolves
    to nobody rather than to whichever merchant was read first.
    """
    cfg = cfg or dict(_FALLBACK_CONFIG)
    suffixes = tuple(cfg.get("corporate_suffixes") or ())
    stopwords = set(cfg.get("stopword_names") or ())
    min_len = int(cfg.get("min_name_length", 4))

    index: dict[str, str] = {}
    ambiguous: set[str] = set()

    for m in merchants:
        slug = str(m.get("merchant_slug") or "").strip()
        if not slug:
            continue
        raw_forms = [
            str(m.get("canonical_name") or ""),
            slug.replace("-", " "),
        ]
        aliases = m.get("aliases")
        if isinstance(aliases, list):
            raw_forms.extend(str(a) for a in aliases)

        forms: set[str] = set()
        for raw in raw_forms:
            folded = fold_text(raw)
            if not folded:
                continue
            forms.add(folded)
            forms.add(strip_corporate_suffix(folded, suffixes))

        for form in forms:
            if not form or form in stopwords:
                continue
            # Multi-word names are unambiguous at any length; the length
            # guard exists to stop a short single word ("Ica", "Hue")
            # claiming any sentence that happens to contain it.
            if " " not in form and len(form) < min_len:
                continue
            claimed = index.get(form)
            if claimed is not None and claimed != slug:
                ambiguous.add(form)
                continue
            index[form] = slug

    for form in ambiguous:
        index.pop(form, None)
    return index


def match_in_text(
    text: Any, index: dict[str, str], cfg: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Longest merchant name occurring in ``text``, or None.

    Latin forms match on word boundaries (space-padded containment), so
    "apple" matches "Apple.com iCloud" — which folds to "apple com icloud"
    — without matching "pineapple". Forms with no ASCII alphanumerics (CJK,
    Cyrillic) match by substring, because those scripts do not delimit words
    with spaces and a boundary rule would never fire.

    Longest wins so "Bank Norwegian" beats a bare "Bank".
    """
    cfg = cfg or dict(_FALLBACK_CONFIG)
    folded = fold_text(text)
    if not folded or not index:
        return None
    padded = f" {folded} "

    best_form: str | None = None
    for form in index:
        if len(form) <= len(best_form or ""):
            continue
        hit = (f" {form} " in padded) if _ASCII_ALNUM.search(form) else (form in folded)
        if hit:
            best_form = form
    if best_form is None:
        return None

    conf = float(cfg.get("confidence", 0.72))
    if " " in best_form:
        conf = min(0.95, conf + float(cfg.get("multiword_bonus", 0.12)))
    return {
        "merchant_slug": index[best_form],
        "matched_name": best_form,
        "confidence": round(conf, 2),
    }
