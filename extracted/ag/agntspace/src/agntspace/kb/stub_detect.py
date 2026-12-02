"""What counts as an unfilled stub — the ONE definition.

A "stub" is a wiki article created because a source MENTIONED an entity
without describing it. Marking the gap instead of inventing content is
correct (Rule 16); the compile pass then offers stubs alongside new sources
so a later source can fill them.

Deciding which articles are stubs used to be ``content.count("[TODO:") >= 3``,
inline in the compile pass. That test cannot be satisfied by a good article.
Measured 2026-07-29 on a live compile: ``anderson-dam`` came back with 3,247
characters of real prose and exactly three ``[TODO:]`` markers, ALL of them
under ``## Open Questions`` and all genuine — "verify construction progress
after the planned January 1 start". Open questions are what that section is
FOR, so a well-authored article carries them permanently. The article was
therefore re-offered as an empty stub on every subsequent sweep, forever, and
the backlog could never drain no matter how well the fills went.

The distinguishing property is PROSE, not marker count. Measured across all
1,760 TODO-bearing articles in the live vault:

    >= 3 TODOs   n=1213   median prose = 0 chars,    p75 = 0
    <  3 TODOs   n= 547   median prose = 3,713 chars, p25 = 1,118

The two populations barely overlap, so the floor below sits in a wide void
and its exact value is not delicate — anything from ~200 to ~800 classifies
within a couple of percent of the same set.

This module is imported by BOTH the compile pass and
``scripts/dev/measure_wiki_scaffolding.py``. Two hand-kept copies of "what is
a stub" would drift, and then the number reported to the user and the number
the engine acts on would disagree — the exact failure this definition exists
to end.
"""

from __future__ import annotations

import re

# arch:deterministic — structural markdown parsing, not content strategy.
_FRONTMATTER = re.compile(r"^---\n.*?\n---\n", re.S)
_TODO_MARKER = re.compile(r"\[TODO:[^\]]*\]")
_BOLD_LABEL = re.compile(r"\*\*[^*]*\*\*:?")
_WIKILINK = re.compile(r"\[\[[^\]]*\]\]")
_MD_LINK = re.compile(r"\[[^\]]*\]\([^)]*\)")
# The trailing \s+ is load-bearing: without it the `*` alternative eats the
# FIRST asterisk of a `**Bold:**` label, after which the bold pattern below no
# longer matches and the label counts as prose. Markdown requires a space after
# a bullet marker anyway, so demanding one is also the more correct parse.
_LIST_BULLET = re.compile(r"^(?:[-*>]\s+|\d+\.\s+)")

#: Below this many characters of real prose, a TODO-bearing article is still
#: scaffolding. See the module docstring for the measured distribution that
#: places it — it sits in the gap between "0 prose" and "p25 = 1,118".
DEFAULT_MIN_PROSE_CHARS = 400


def strip_frontmatter(text: str) -> str:
    """Article body with the YAML frontmatter block removed."""
    return _FRONTMATTER.sub("", text, count=1)


def prose_chars(body: str) -> int:
    """Characters of actual prose in *body*.

    Everything structural is removed first: headings, horizontal rules, list
    bullets, ``[TODO:]`` markers, bold section labels, and CITATIONS.

    Stripping citations is load-bearing. An empty stub's only non-TODO line
    is typically ``- [[Source|Source.pdf]]`` under ``## Sources``; counting
    that as prose reports a 41%-scaffolding wiki as 0% scaffolding (measured
    — the first version of the yardstick did exactly that).
    """

    kept = 0
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("---"):
            continue
        line = _LIST_BULLET.sub("", line)
        line = _TODO_MARKER.sub("", line)
        line = _BOLD_LABEL.sub("", line)
        line = _WIKILINK.sub("", line)
        line = _MD_LINK.sub("", line)
        kept += len(line.strip(" :.-|,"))
    return kept


def is_stub_article(
    content: str,
    *,
    min_prose_chars: int = DEFAULT_MIN_PROSE_CHARS,
) -> bool:
    """True when *content* is an article the compile pass should try to fill.

    Two conditions, both required:

    * it carries at least one ``[TODO:]`` marker — an article with no gap
      markers is not claiming to be incomplete, whatever its length; and
    * it has less than *min_prose_chars* characters of real prose.

    *content* may include frontmatter; it is stripped here so callers cannot
    forget to.
    """

    body = strip_frontmatter(content)
    if "[TODO:" not in body:
        return False
    return prose_chars(body) < min_prose_chars
