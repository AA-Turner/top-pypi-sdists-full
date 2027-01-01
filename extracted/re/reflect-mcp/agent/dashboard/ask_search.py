# @scry.entry
# id: code.ask-ledger-search~79dc67e3
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:ask-ledger", "ask-ledger", "topic:search", "search", "topic:ask-page", "ask-page", "scope:dashboard", "dashboard", "R18"]
# summary: >
#   `reflect ask search`: finds asks and reflect chat exchanges in the whole ask ledger by
#   words and a time window, or by exchange id, and prints them word for word (unit R18 of the
#   running context page design). The newest matches are whole up to 24,000 characters and 10
#   exchanges, older ones one line each. Reads the live ledger by path; calls no model.
#   Also: ask search, ledger search, chat exchange search, search older asks, not on the page,
#   REFLECT_ASK_LEDGER_FILE.
# rationale: >
#   The ask page shows older exchanges as lines, summaries or day counts, so a fork asked about
#   an older topic had nothing to search with (question 148).
# applies: searching what was asked earlier, changing what `reflect ask search` prints, changing the page's ask ledger rule
# seeded_questions:
#   - "How do I search the ask ledger?"
#   - "How does a fork find an ask that is not on the ask page?"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.voice-ask-ledger~7669f4c4"
# @scry.entry.end
"""Search the ask ledger (``reflect ask search``).

The exchanges are ``running_context.exchanges``' grouping of the whole
ledger: an ask with its addenda and track updates under its ask id, a
reflect chat line with its answer under its chat id. Those are the ids
the ask page shows.
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import running_context as rc
from agent.dashboard import voice_ledger

MAX_CHARS = 24_000      # default size of a text search's output
LIMIT = 10              # default number of whole exchanges
MAX_LINES = 100         # one-line matches listed
_HEAD_ROOM = 300        # characters kept for the first line and the counts
_UNITS = {"m": 60, "h": 3600, "d": 86400}


class BadRequest(ValueError):
    """A wrong argument, or no ledger to search (exit 2)."""


def ledger_path() -> Path:
    """The live ledger, read where it is. Not ``voice_ledger.ledger_file``,
    which gives a process that does not own the live voice state an empty
    private copy. REFLECT_ASK_LEDGER_FILE overrides it."""
    override = os.environ.get("REFLECT_ASK_LEDGER_FILE")
    if override:
        return Path(override)
    from agent.lib import questions as Q  # noqa: PLC0415
    return Q.main_root() / "agent" / "runtime" / "state" / voice_ledger.LEDGER_NAME


def parse_when(value: str, end: bool, now: float) -> str:
    """A ``--since``/``--until`` value as an ISO time: a UTC date (its
    start, or its end for ``--until``), a UTC time, or a length of time
    before now (``30m``, ``36h``, ``3d``)."""
    m = re.fullmatch(r"(\d+)([mhd])", value)
    if m:
        return rc._iso(now - int(m.group(1)) * _UNITS[m.group(2)])
    for fmt, whole_day in (("%Y-%m-%d", True), ("%Y-%m-%dT%H:%MZ", False),
                           ("%Y-%m-%dT%H:%M:%SZ", False)):
        try:
            parsed = time.strptime(value, fmt)
        except ValueError:
            continue
        if whole_day:
            return value + ("T23:59:59Z" if end else "T00:00:00Z")
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", parsed)
    raise BadRequest(f"not a time: {value!r} (a date 2026-12-23, a time "
                     "2026-12-23T14:00Z, or 36h, 3d)")


def _exchanges(rows: list[dict]) -> list[dict]:
    """Every exchange of the ledger, ``/clear`` or not, each with its rows
    (``raw``, as the ledger holds them), oldest first."""
    rows = [r for r in rows if r.get("kind") != "clear"]
    by_id: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("kind") in ("ask", "addendum", "update", "confirm"):
            by_id.setdefault(r.get("ask_id") or "", []).append(r)
    chat_rows = [r for r in rows if r.get("kind") == "chat"]
    items = rc.exchanges(rows)
    out = []
    for ex in items:
        if ex["kind"] == "ask":
            raw = by_id.get(ex["id"], [])
        else:
            raw = _chat_rows(ex["row"], chat_rows)
        out.append({**ex, "raw": raw})
    return out


def _chat_rows(group: dict, chat_rows: list[dict]) -> list[dict]:
    """The ledger rows of one chat exchange: the rows whose typed line is
    one of its lines, written from its time on, one for each line."""
    want = list(group.get("lines") or [])
    out = []
    for r in chat_rows:
        if not want:
            break
        text = r.get("text") or ""
        if text in want and (r.get("at") or "") >= (group.get("at") or ""):
            want.remove(text)
            out.append(r)
    return out


def _directives(ex: dict) -> list[str]:
    row = ex["row"]
    rows = [row] + list(row.get("addenda") or [])
    return [f'{d.get("track")} "{d.get("subject") or ""}"'
            for _r, d in rc.directive_entries(rows)]


def searched_text(ex: dict) -> str:
    row = ex["row"]
    if ex["kind"] == "chat":
        parts = list(row.get("lines") or []) + [row.get("reply") or ""]
    else:
        parts = []
        for r in [row] + list(row.get("addenda") or []):
            parts += [r.get("text") or "", r.get("result") or ""]
        for u in row.get("updates") or []:
            parts += [u.get("track") or "", u.get("text") or ""]
        parts += _directives(ex)
    return "\n".join(parts)


def _plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def _times(ex: dict) -> list[str]:
    return [r.get("at") for r in ex["raw"] if r.get("at")] or [ex["at"]]


def whole_block(ex: dict) -> str:
    """The exchange printed whole: a head line, then every row with its time
    and its words, nothing cut."""
    row = ex["row"]
    out = [f"### {ex['kind']} {ex['id']}, {ex['at']}, {row.get('status') or '?'}", ""]
    if ex["kind"] == "chat":
        for r in ex["raw"]:
            out += [f"{r.get('at') or '?'} typed:", r.get("text") or "", ""]
        if not ex["raw"]:
            for line in row.get("lines") or []:
                out += ["typed:", line, ""]
        out += [f"{ex['at']} reflect answered:", row.get("reply") or "(none)", ""]
        return "\n".join(out)
    out += [f"{ex['at']} ask:", row.get("text") or "", "",
            f"{ex['at']} result:", row.get("result") or "(none)", ""]
    for ad in row.get("addenda") or []:
        at = ad.get("at") or "?"
        out += [f"{at} addendum {ad.get('job_id') or ''} "
                f"({ad.get('status') or '?'}):", ad.get("text") or "", "",
                f"{at} result:", ad.get("result") or "(none)", ""]
    for u in row.get("updates") or []:
        out += [f"{u.get('at') or '?'} update from {u.get('track') or 'a track'}:",
                u.get("text") or "", ""]
    sent = _directives(ex)
    if sent:
        out += ["directives sent: " + "; ".join(sent), ""]
    return "\n".join(out)


def search(terms: list[str] | None = None, ids: list[str] | None = None,
           since: Optional[str] = None, until: Optional[str] = None,
           kind: Optional[str] = None, limit: int = LIMIT,
           max_chars: int = MAX_CHARS, now: Optional[float] = None,
           path: Optional[Path] = None,
           rows: Optional[list[dict]] = None) -> dict:
    """The search (over ``rows`` when given, else the ledger file): ``{ids: ...}`` or a text search over the ledger. Returns
    ``{code, searched, first, last, whole, lines, rest, missing, terms,
    since, until}``; ``whole`` holds exchanges, oldest first."""
    terms = [t for t in (terms or []) if t.strip()]
    ids = list(ids or [])
    if bool(terms) == bool(ids):
        raise BadRequest("give either the words to search for or --id")
    if kind not in (None, "ask", "chat"):
        raise BadRequest("--kind is ask or chat")
    if ids and (since or until or kind):
        raise BadRequest("--id takes no --since, --until or --kind")
    if limit < 1 or max_chars < 1:
        raise BadRequest("--limit and --max-chars are at least 1")
    now = time.time() if now is None else now
    lo = parse_when(since, False, now) if since else ""
    hi = parse_when(until, True, now) if until else ""
    if rows is None:
        path = path or ledger_path()
        rows = voice_ledger.read_rows(path)
    if not rows:
        raise BadRequest(f"the ask ledger is missing or empty: {path}")
    stamps = sorted(r.get("at") for r in rows if r.get("at"))
    everything = _exchanges(rows)
    result = {"terms": terms, "since": lo, "until": hi,
              "searched": len(everything), "first": stamps[0] if stamps else "?",
              "last": stamps[-1] if stamps else "?", "whole": [], "lines": [],
              "rest": 0, "missing": [], "matched": 0}
    if ids:
        by_id = {e["id"]: e for e in everything}
        found = [by_id[i] for i in ids if i in by_id]
        result["whole"] = sorted(found, key=lambda e: (e["at"], e["id"]))
        result["missing"] = [i for i in ids if i not in by_id]
        result["matched"] = len(found)
        result["code"] = 1 if result["missing"] else 0
        return result
    wanted = [_plain(t) for t in terms]
    matches = []
    for ex in everything:
        if kind and ex["kind"] != kind:
            continue
        if lo or hi:
            if not any((not lo or t >= lo) and (not hi or t <= hi)
                       for t in _times(ex)):
                continue
        hay = _plain(searched_text(ex))
        if all(w in hay for w in wanted):
            matches.append(ex)
    result["matched"] = len(matches)
    result["code"] = 0 if matches else 1
    _fit(result, matches, limit, max_chars)
    return result


def _fit(result: dict, matches: list[dict], limit: int, max_chars: int) -> None:
    """The newest matches whole while they fit both limits (the newest one
    in any case); every older match one line, at most MAX_LINES, the oldest
    ones counted."""
    if not matches:
        return
    lines = [rc._bridge_line(e) for e in matches]
    k, used = 0, _HEAD_ROOM
    for i in range(len(matches) - 1, -1, -1):
        size = len(whole_block(matches[i])) + 1
        older = sum(len(x) + 1 for x in lines[max(0, i - MAX_LINES):i])
        if k and (k >= limit or used + size + older > max_chars):
            break
        used += size
        k += 1
    cut = len(matches) - k
    listed: list[str] = []
    for line in reversed(lines[:cut]):
        if len(listed) >= MAX_LINES or used + len(line) + 1 > max_chars:
            break
        used += len(line) + 1
        listed.append(line)
    result["whole"] = matches[cut:]
    result["lines"] = listed[::-1]
    result["rest"] = cut - len(listed)


def _window(result: dict) -> str:
    if not (result["since"] or result["until"]):
        return ""
    return (f", between {result['since'] or 'the start'} and "
            f"{result['until'] or 'now'}")


def as_text(result: dict) -> str:
    span = f"{result['first']} to {result['last']}"
    out: list[str] = []
    if result["terms"]:
        said = " ".join(f'"{t}"' for t in result["terms"])
        if not result["matched"]:
            return (f"No match for {said} in the ask ledger: "
                    f"{result['searched']} exchanges searched, {span}"
                    f"{_window(result)}")
        out += [f"{result['matched']} of {result['searched']} exchanges match "
                f"{said}{_window(result)}; the ledger runs {span}.", ""]
        if result["rest"]:
            out += [f"({result['rest']} older matches not listed)", ""]
        if result["lines"]:
            out += result["lines"] + [""]
    out += [whole_block(e) for e in result["whole"]]
    out += [f"no exchange with id {i}" for i in result["missing"]]
    return "\n".join(out).rstrip("\n")


def as_json(result: dict) -> str:
    return json.dumps({
        "terms": result["terms"],
        "window": {"since": result["since"], "until": result["until"]},
        "searched": result["searched"], "matched": result["matched"],
        "first": result["first"], "last": result["last"],
        "whole": [{"id": e["id"], "kind": e["kind"], "rows": e["raw"]}
                  for e in result["whole"]],
        "lines": result["lines"], "rest": result["rest"],
        "missing": result["missing"],
    }, ensure_ascii=False)
