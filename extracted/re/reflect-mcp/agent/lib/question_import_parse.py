# @scry.entry
# id: code.question-import-parse~60fbfea2
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:ask-ledger", "ask-ledger", "B4", "PENDING-block"]
# summary: >
#   Reads the voice ask ledger for unit B4 of the question registry:
#   splits each PENDING and RESOLVED block into numbered question segments
#   (number, text, lettered options, recommendation, context) and folds
#   them in time order into one entry per (number, text) with its posts
#   and whether a later RESOLVED block closed it. Also: PENDING block
#   format, ask-ledger.jsonl parser, legacy question parser, pins,
#   question N: head, option line xx) label, (Recommended) marker.
# rationale: >
#   The design left the PENDING head format open; this module is the
#   written-down answer, and the importer plans from what it returns.
# applies: >
#   changing how legacy questions are read from ask-ledger.jsonl, reading
#   a PENDING block, debugging why a legacy question was not imported
# seeded_questions:
#   - "What does a PENDING block look like in ask-ledger.jsonl?"
#   - "How are legacy question numbers and letters parsed?"
# implements:
#   - "design.question-registry~9b310be9"
# @scry.entry.end
"""Parse the PENDING / RESOLVED blocks of the voice ask ledger.

Format found in agent/runtime/state/ask-ledger.jsonl (2026-12-24):

* A row of kind ``ask`` or ``addendum`` carries the blocks a fork ended
  its reply with in ``pins`` (a list of ``{kind, head, body}``). Older rows
  have an empty ``pins`` and the fenced block still sits in ``result``.
* ``kind`` is PENDING (open, or a read-back draft whose head starts with
  "Directive to") or RESOLVED (the same first line, closing it).
* A question block's head is ``question <N>: <text>``. The label may be
  alone on its line, so the head is then the next line. More questions
  follow in the body, each starting ``question <N>: <text>`` (often as
  ``- `` list items).
* An option is ``<keys>) <label>`` (often ``- <keys>) <label>``), keys
  being one to three letters. ``(Recommended)`` marks the fork's pick.
* Any other line is context for the question above it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from agent.lib import questions as Q

_START = re.compile(
    r"^\s*(?:[-*]\s+)?\**question\s+(\d+)\**\s*[:.)\u2013\u2014-]\s*(.*)$",
    re.IGNORECASE)
_OPTION = re.compile(r"^\s*(?:[-*]\s+)?([a-z]{1,3})\)\s+(.*\S)\s*$")
_REC = re.compile(r"\s*[(\[]?\b(?:now\s+)?recommended\b[)\]]?\.?\s*$",
                  re.IGNORECASE)
Q_MAX = 1000          # question text
LABEL_MAX = 700       # one option label


def norm(text: str) -> str:
    """Comparable form of a question's text: case, spacing and a trailing
    full stop do not matter."""
    return Q._squash(text).strip(" \"'.")


def same(a: str, b: str) -> bool:
    """The same question, allowing for a light rewording."""
    na, nb = norm(a), norm(b)
    return na == nb or Q._overlap(Q._tokens(na), Q._tokens(nb)) >= 0.6


def _cut(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n - 1].rstrip() + "\u2026"


def segments(head: str, body: str = "") -> list[dict]:
    """The numbered questions in one block: ``{n, q, options, rec,
    context}`` each, where options are ``{key, label}`` and rec is an
    option index or None. A block that does not start with
    ``question <N>`` (a read-back draft) has none."""
    out: list[dict] = []
    cur: dict | None = None
    lines = [ln for ln in (head + "\n" + (body or "")).splitlines()]
    for ln in lines:
        m = _START.match(ln)
        if m:
            cur = {"n": int(m.group(1)), "q": m.group(2).strip(),
                   "options": [], "rec": None, "ctx": []}
            out.append(cur)
            continue
        if cur is None:
            if ln.strip():
                return []
            continue
        o = _OPTION.match(ln)
        if o:
            label = o.group(2).strip()
            if _REC.search(label):
                cur["rec"] = len(cur["options"])
                label = _REC.sub("", label).strip() or label
            cur["options"].append({"key": o.group(1),
                                   "label": _cut(label, LABEL_MAX)})
        elif ln.strip():
            text = re.sub(r"^\s*[-*]\s+", "", ln).strip()
            if not cur["q"]:
                cur["q"] = text
            else:
                cur["ctx"].append(text)
    res = []
    for s in out:
        ctx = "\n".join(s.pop("ctx"))
        ctx = re.sub(r"^context:\s*", "", ctx, flags=re.IGNORECASE)
        if s["q"]:
            s["q"], s["context"] = _cut(s["q"], Q_MAX), ctx
            res.append(s)
    return res


def read_rows(ledger: Path) -> list[dict]:
    rows: list[dict] = []
    try:
        text = Path(ledger).read_text("utf-8", errors="replace")
    except OSError:
        return rows
    for ln in text.splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get("kind") in ("ask", "addendum"):
            rows.append(r)
    return rows


def row_blocks(row: dict) -> list[dict]:
    """The blocks of one ledger row: its ``pins``, else the fenced blocks
    still inside ``result``."""
    pins = row.get("pins")
    if isinstance(pins, list) and pins:
        return [p for p in pins if isinstance(p, dict)]
    from agent.dashboard import voice_ask_pins  # noqa: PLC0415
    return voice_ask_pins.extract(str(row.get("result") or ""))[1]


def fold(rows: list[dict]) -> dict[str, Any]:
    """Fold every block in time order. Returns ``entries`` (one per
    number and text: ``{n, seg, posts, last_at, state}``), ``seen`` (every
    number any block named) and counters for blocks that held no question.
    """
    entries: list[dict] = []
    by_n: dict[int, list[dict]] = {}
    seen: set[int] = set()
    read_backs = 0
    order = sorted(range(len(rows)), key=lambda i: (rows[i].get("at") or "", i))
    for i in order:
        row = rows[i]
        at, ask_id = row.get("at") or "", str(row.get("ask_id") or "")
        for blk in row_blocks(row):
            kind = blk.get("kind")
            segs = segments(str(blk.get("head") or ""), str(blk.get("body") or ""))
            if not segs:
                read_backs += kind == "PENDING"
                continue
            for seg in segs:
                seen.add(seg["n"])
                mine = by_n.setdefault(seg["n"], [])
                hit = next((e for e in mine if same(e["seg"]["q"], seg["q"])), None)
                if kind == "RESOLVED":
                    for e in ([hit] if hit else []):
                        e["state"] = "resolved"
                    continue
                if hit is None:
                    hit = {"n": seg["n"], "posts": [], "state": "open"}
                    mine.append(hit)
                    entries.append(hit)
                hit.update(seg=seg, last_at=at, state="open")
                if ask_id and ask_id not in [p[0] for p in hit["posts"]]:
                    hit["posts"].append((ask_id, at))
    return {"entries": entries, "seen": seen, "read_backs": read_backs}
