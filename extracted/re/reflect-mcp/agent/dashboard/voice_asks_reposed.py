# @scry.entry
# id: code.voice-asks-reposed~d8fa4b98
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:asks-page", "asks-page", "topic:question-registry", "question-registry",
#        "scope:dashboard", "dashboard"]
# summary: >
#   Finds a registry question posted again in an ask's answer or addendum
#   (a bold `**N. ...?**` block for a question another ask, a track or a
#   session minted), so the Asks page draws it as a question card there.
#   `split` cuts a text into Markdown and question numbers; `numbers` lists
#   them for the index row; `add_history_parts` gives a history event its
#   `parts`. The link is read from the text, not recorded in the registry.
#   Also: re-posed question, question posted again, plain text question,
#   render_block, question card on a later ask.
# rationale: >
#   A card was drawn only on the ask that minted a question, so a later
#   ask that posted it again showed plain Markdown (originator,
#   2026-12-26). Reading the text needs no writer to remember a second
#   call, and works for asks that already ran.
# applies: >
#   changing how a question posted again is found, or the shape of the
#   block `reflect question show --format block` returns
# seeded_questions:
#   - "How does the Asks page know an ask posted a question again?"
#   - "Why is a bold numbered question drawn as a card?"
# @scry.entry.end
"""Registry questions posted again in an ask's text."""
from __future__ import annotations

import re
from typing import Callable, Iterable, Optional

_HEADER = re.compile(r"^ {0,3}\*\*(\d{1,6})\.\s")
_FENCE = re.compile(r"^ {0,3}(```|~~~)")
# The lines of a block that lists no options.
_LEAD = re.compile(r"^ {0,3}(context|recommend|i recommend)", re.I)


def _headers(lines: list[str]) -> list[tuple[int, int, int, str]]:
    """(first line, line after the header, n, the bold words) for each
    bold numbered question outside a code fence."""
    out, fence = [], ""
    for i, line in enumerate(lines):
        f = _FENCE.match(line)
        if f:
            fence = "" if fence == f.group(1) else (fence or f.group(1))
            continue
        m = None if fence else _HEADER.match(line)
        if not m:
            continue
        # The bold may close on a later line of the same paragraph.
        words = line[m.end():]
        j = i + 1
        while "**" not in words and j < len(lines) and lines[j].strip():
            words += " " + lines[j].strip()
            j += 1
        words, closed, _ = words.partition("**")
        if closed and words.rstrip().endswith("?"):
            out.append((i, j, int(m.group(1)), words.strip()))
    return out


def _option_line(keys: Iterable[str]) -> re.Pattern:
    """A line that lists one of the keys: `k`, k) or (k), with or without a
    list marker. A bare word is not one, so prose cannot match."""
    k = "|".join(re.escape(x) for x in keys)
    return re.compile(rf"^ {{0,3}}(?:[-*+]\s+)?(?:\*\*)?(?:`(?:{k})`|(?:{k})[).:]|\((?:{k})\))(?:\*\*)?(?:\s|$)")


def _same_words(a: str, b: str) -> bool:
    norm = lambda s: " ".join(re.sub(r"[`*_]", "", s).lower().split())  # noqa: E731
    return bool(a) and norm(a) == norm(b)


def _block_end(lines: list[str], start: int, limit: int, view: dict, words: str) -> Optional[int]:
    """The line after the block that starts at ``start``, or None when the
    lines are not this question: they list none of its option letters and
    do not repeat its words (a list numbered by hand can reuse a number)."""
    keys = [o["key"] for o in view.get("options") or [] if o.get("key")]
    option = _option_line(keys) if keys else None
    first = next((i for i in range(start, limit) if option and option.match(lines[i])), None)
    if first is not None:
        end, blank = first + 1, False
        for i in range(first + 1, limit):
            line = lines[i]
            if not line.strip():
                blank = True
                continue
            # After a blank line only another option or an indented line
            # still belongs to the list.
            if blank and not (option.match(line) or line.startswith("  ")):
                break
            end, blank = i + 1, False
        return end
    if not _same_words(words, view.get("q") or ""):
        return None
    end, i = start, start
    while i < limit:
        if not lines[i].strip():
            i += 1
        elif _LEAD.match(lines[i]):
            while i < limit and lines[i].strip():
                i += 1
            end = i
        else:
            break
    return end


def split(text: str, by_n: dict[int, dict], own: set[int]) -> Optional[list[dict]]:
    """``text`` as [{"text": markdown} | {"n": number}], each block of a
    question not in ``own`` replaced by its number; None when it posts
    none again."""
    lines = (text or "").split("\n")
    headers = _headers(lines)
    parts: list[dict] = []
    done = 0

    def keep(upto: int) -> None:
        chunk = "\n".join(lines[done:upto]).strip("\n")
        if chunk.strip():
            parts.append({"text": chunk})

    for h, (start, after, n, words) in enumerate(headers):
        view = by_n.get(n)
        if view is None or n in own or start < done:
            continue
        limit = headers[h + 1][0] if h + 1 < len(headers) else len(lines)
        end = _block_end(lines, after, limit, view, words)
        if end is None:
            continue
        keep(start)
        parts.append({"n": n})
        done = end
    if not any("n" in p for p in parts):
        return None
    keep(len(lines))
    return parts


def has_header(text: str) -> bool:
    """Cheap test before the registry is read."""
    return "**" in (text or "") and bool(_headers(text.split("\n")))


def own_numbers(ids: set[str], views: Iterable[dict]) -> set[int]:
    """The questions the ask with these job ids posed itself."""
    return {v["n"] for v in views
            if (v.get("by") or {}).get("kind") == "ask" and str((v.get("by") or {}).get("ask_id")) in ids}


def numbers(texts: Iterable[str], by_n: dict[int, dict], own: set[int]) -> list[int]:
    """The questions posted again in ``texts``, in the order first seen."""
    out: list[int] = []
    for text in texts:
        for p in split(text, by_n, own) or []:
            if "n" in p and p["n"] not in out:
                out.append(p["n"])
    return out


def add_history_parts(history: dict, render: Callable[[str], str],
                      registry: Callable[[], list[dict]]) -> dict:
    """Give each result or addendum event that posts a question again its
    ``parts``: [{"html"} | {"n"}]. ``html`` and ``text`` stay as they are,
    for a view that draws no cards. ``registry`` is read only when an event
    has a bold numbered question. A render that fails leaves the event
    without parts."""
    events = history.get("events") or []
    hits = [e for e in events if e.get("kind") in ("result", "addendum") and has_header(e.get("text") or "")]
    if not hits:
        return history
    views = registry()
    by_n = {v["n"]: v for v in views}
    own = own_numbers({str(e.get("job_id")) for e in events}, views)
    for ev in hits:
        parts = split(ev["text"], by_n, own)
        if parts is None:
            continue
        try:
            ev["parts"] = [{"n": p["n"]} if "n" in p else {"html": render(p["text"])} for p in parts]
        except Exception:  # noqa: BLE001 - the whole text is drawn instead
            continue
    return history
