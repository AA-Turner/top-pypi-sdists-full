"""The one ASCII slug generator (Rule 12 — strategy lives in one place).

Five call sites used to carry their own ``_slugify`` and they disagreed on
accented input. Measured 2026-07-21, all fed "Straße"::

    entity_registry   'strasse'   (fold table + NFKD — the only fully-correct one)
    finance/merchants 'strae'     (NFKD + ascii-ignore: drops the atomic ß)
    journal/service   'strae'     (same)
    agent/tools       'strae'     (same)
    automation/news   'stra-e'    (no NFKD at all: splits on the ß)
    api/routes/skills 'strae'     (no NFKD: deletes the ß)

Three folded the common European accents (å/ä/ö/é decompose under NFKD, so
``ascii`` ignore keeps the base letter) but dropped the *atomic* Latin
codepoints NFKD can't split (ß/ø/æ/ð/þ/ł). Two folded nothing and deleted
every accent — "Örebro" → "rebro", which then collides with an unrelated
"Rebro" and lets the exact-slug tier merge two distinct entities.

This module is the single correct implementation. Lowercase → explicit fold
table for the atomic codepoints → NFKD-decompose and drop the combining marks
→ ``[^a-z0-9]+`` to hyphens. Dropping the marks (rather than letting the
``[^a-z0-9]`` rule turn them into separators) is what keeps "Bastuförening"
one token instead of "bastuf-rening".

Slugs stay ASCII (Rule 11 — slugs, cite keys and frontmatter keys are stable
technical identifiers, not user-facing text); only the *mapping* changes from
delete to fold.

Verification note: never judge accented output by eye off a console — a
Windows cp1252 terminal renders a correct 'ä' identically to a corrupt
character. Assert against source-string literals, or inspect with ``repr`` +
``ord`` + ``unicodedata.name`` (lessons.md ``console-render-and-partial-column-fake-bugs``).
"""

from __future__ import annotations

import hashlib
import re
import unicodedata

# Atomic Latin codepoints that NFKD does NOT decompose (they are single
# codepoints, not base+combining-mark), so they need an explicit fold.
# Lowercase only — ``ascii_slug`` lowercases before transliterating.
# Deliberately small: the Nordic / German / Slavic-Latin letters a European
# vault actually hits. NFKD covers everything else (ä ö å é ü ñ ç à …).
_TRANSLITERATE: dict[str, str] = {  # arch:deterministic — ASCII-fold table for atomic Latin codepoints; NFKD covers the rest
    "ß": "ss", "ø": "o", "æ": "ae", "œ": "oe",
    "đ": "d", "ð": "d", "þ": "th", "ł": "l", "ħ": "h", "ı": "i",
}

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def _fold_to_ascii(text: str) -> str:
    """Lowercase and transliterate to an ASCII ``[a-z0-9-]`` slug body.

    Returns the folded slug (may be empty when *text* has no Latin
    alphanumerics — the caller decides the fallback). This is the shared
    core; the public entry point is :func:`ascii_slug`.
    """
    lowered = text.lower()
    for src, dst in _TRANSLITERATE.items():
        if src in lowered:
            lowered = lowered.replace(src, dst)
    # NFKD splits "ä" into "a" + combining diaeresis; dropping the marks folds
    # it to "a" WITHOUT the [^a-z0-9] rule turning the mark into a separator
    # (which is what split "bastuförening" into "bastuf-rening").
    folded = "".join(
        ch for ch in unicodedata.normalize("NFKD", lowered)
        if not unicodedata.combining(ch)
    )
    return _NON_ALNUM.sub("-", folded).strip("-")


def ascii_slug(
    text: str,
    *,
    max_len: int | None = None,
    empty_fallback: str | None = None,
    hash_fallback: bool = False,
) -> str:
    """Convert an arbitrary name to a stable, ASCII-safe slug.

    The common case — a Latin name — folds accents to their base letter and
    hyphenates the rest: ``"Café Möte"`` → ``"cafe-mote"``. Plain-ASCII names
    are unchanged, so the overwhelming majority of slugs do not churn.

    Args:
        text: the source name. May contain any Unicode.
        max_len: cap the slug length (applied to the folded body only, never
            to a fallback — so a hash fallback stays intact). Trailing hyphens
            left by the cut are trimmed.
        empty_fallback: returned verbatim when the folded body is empty (an
            all-non-Latin name, or punctuation-only). Mutually exclusive with
            ``hash_fallback``; if both are given, ``hash_fallback`` wins.
        hash_fallback: when the folded body is empty, return a deterministic
            ``ent-<sha1(text)[:12]>`` instead. Unique per distinct source, so
            two different all-CJK names never collide on the empty slug (the
            F4 guard the knowledge graph depends on). ``max_len`` never
            truncates it.

    Returns:
        An ASCII slug. Empty string only when the body is empty AND no
        fallback was requested (``finance/merchants`` and ``journal`` rely on
        this — they decide their own fallback).
    """
    body = _fold_to_ascii(text)
    if body:
        if max_len is not None and max_len > 0:
            body = body[:max_len].rstrip("-")
        return body
    # Empty body → the caller's chosen fallback.
    if hash_fallback:
        digest = hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:12]
        return f"ent-{digest}"
    if empty_fallback is not None:
        return empty_fallback
    return ""
