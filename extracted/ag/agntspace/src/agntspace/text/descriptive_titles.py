"""Description-shaped titles — the one classifier behind two consumers.

A wiki page or graph entity must be named after a THING ("Ada Lovelace",
"Euler's identity", "Boalife Felicia"). When image ingest records what the
vision model *saw* — "Overview of residential architectural features",
"Implied role from the image", "Bild av en båt" — the name is a description
of a source, not a referent, so nothing can ever fill the page: the compile
pass stubs it and the pseudo-entity detector re-offers it forever.

Two consumers, ONE function (2026-08-23; Rule 26's "a reason is recorded or
recovered, never re-derived" — two implementations of "is this a
description" would be free to disagree):

* ``automation.pseudo_entity_detector`` — the Rule-21 detector, which has AGE
  as evidence (a description-shaped title that is STILL a stub after
  ``min_age_days``) and therefore runs the broader pattern set.
* ``kb.service`` — the extraction-time gate on ingest ``CREATE`` lines and on
  the entity / concept / image-``depicts`` name parsers, which has NO
  evidence beyond the string and therefore runs only the shared, shape-only
  patterns. The split lives in the YAML (``descriptive_title_patterns`` vs
  ``detector_only_patterns`` in
  ``_meta/pseudo-entity-detect/config/detect.yaml``), not here (Rule 12).

Everything here is pure: no I/O, no config loading.
"""

from __future__ import annotations

import logging
import re

log = logging.getLogger(__name__)


def norm_title(text: str) -> str:
    """Casefold + collapse whitespace. Unicode-preserving on purpose.

    NOT ASCII-folded: the patterns are matched per language against the title
    as written, so a Swedish rule must see "Bild av …" with its own letters
    (Rule 11).
    """
    return re.sub(r"\s+", " ", (text or "").strip()).casefold()


def title_looks_descriptive(
    title: str,
    patterns: dict[str, list[str]],
    *,
    max_words: int = 7,
) -> str | None:
    """Return the matching rule name (``"<lang>:<regex>"``), or None.

    ``patterns`` is the multilingual block from the skill YAML:
    ``{lang: [regex, ...]}``. Every language's patterns are tried — a vault is
    routinely mixed (English and Swedish articles side by side), and asking
    the caller to detect the title's language first would add a failure mode
    to save nothing.

    ``max_words`` is the news-headline discriminator. A digest article's title
    IS its headline, and headlines open with the same interrogatives a
    self-referential placeholder does — measured on the live vault, the
    patterns matched "What Google has teased about Gemini 4" and "Why Being
    Locked Out of Frontier AI is The Sovereignty Threat Canada Missed". What
    separates them is length, not vocabulary. ``0`` disables the cap.
    """

    needle = norm_title(title)
    if not needle:
        return None
    if max_words > 0 and len(needle.split()) > max_words:
        return None
    for lang, exprs in sorted((patterns or {}).items()):
        if not isinstance(exprs, list):
            continue
        for expr in exprs:
            if not isinstance(expr, str) or not expr:
                continue
            try:
                if re.search(expr, needle, re.UNICODE):
                    return f"{lang}:{expr}"
            except re.error:
                # A hand-edited YAML can hold a broken regex. Skipping the one
                # bad pattern beats failing the whole scan closed, which would
                # look identical to "nothing found".
                log.warning("descriptive-title: bad pattern in %r: %r", lang, expr)
                continue
    return None


def merge_pattern_blocks(*blocks: object) -> dict[str, list[str]]:
    """Union several ``{lang: [regex, ...]}`` blocks, preserving order and
    dropping exact duplicates. Non-dict blocks are ignored (a missing YAML
    key is not an error)."""
    out: dict[str, list[str]] = {}
    for block in blocks:
        if not isinstance(block, dict):
            continue
        for lang, exprs in block.items():
            if not isinstance(exprs, list):
                continue
            bucket = out.setdefault(str(lang), [])
            for expr in exprs:
                if isinstance(expr, str) and expr and expr not in bucket:
                    bucket.append(expr)
    return out
