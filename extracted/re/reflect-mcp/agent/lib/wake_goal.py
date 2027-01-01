# @scry.entry
# id: code.wake-goal~7bf44771
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:wake-goal", "wake-goal", "topic:wake-page", "wake-page",
#        "topic:acceptance-criteria", "acceptance-criteria", "scope:lib", "lib"]
# summary: >
#   Reads what a wake is trying to do: read_goal() takes the Goal and the
#   acceptance criteria out of a directive or followup, own_goal() shapes
#   what a wake recorded itself with set_plan. Criteria come from a
#   "## Acceptance" (or Acceptance criteria, Deliverable, Done when)
#   section or an "Acceptance:" line; a section with check boxes wins,
#   and its ticks are kept. Also: wake goal, end state, acceptance
#   section parser, definition of done.
# rationale: >
#   The wake page showed only what a wake was doing at this moment, not
#   what it would have done when finished.
# applies: >
#   changing which parts of a directive count as acceptance criteria,
#   debugging a wake page with no goal or a wrong one
# seeded_questions:
#   - "Where do a wake page's acceptance criteria come from?"
#   - "Which heading does a directive need for its criteria to show?"
# @scry.entry.end
"""The goal and acceptance criteria of a wake."""

from __future__ import annotations

import re

MAX_ITEMS = 12
MAX_ITEM = 300
MAX_GOAL = 400

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
_ITEM = re.compile(r"^( *)(?:[-*+]|\d+[.)])\s+(?:\[([ xX])\]\s+)?(.*)$")
# The headings that hold criteria, in the order one is preferred.
_CRITERIA = (re.compile(r"^(acceptance|done when|definition of done)\b", re.I),
             re.compile(r"^deliverables?\b", re.I))
_LINE = re.compile(r"^\**(?:acceptance(?: criteria| check)?|done when)\**\s*:\**\s+(\S.*)$", re.I)
_BOX = re.compile(r"^\[([ xX])\]\s+")


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def _outside_code(body: str) -> list[str]:
    """The body's lines without comments and fenced code."""
    out, fence = [], ""
    for line in re.sub(r"<!--.*?-->", "", body, flags=re.S).split("\n"):
        mark = line.lstrip()[:3]
        if fence:
            fence = "" if mark == fence else fence
        elif mark in ("```", "~~~"):
            fence = mark
        else:
            out.append(line.rstrip())
    return out


def _sections(lines: list[str]) -> list[tuple[str, list[str]]]:
    """(heading, lines under it up to the next heading of its level or higher)."""
    heads = [(i, len(m[1]), m[2]) for i, line in enumerate(lines) if (m := _HEADING.match(line))]
    out = []
    for k, (i, level, title) in enumerate(heads):
        end = next((j for j, other, _ in heads[k + 1:] if other <= level), len(lines))
        out.append((title.strip("*: "), lines[i + 1:end]))
    return out


def _paragraph(lines: list[str]) -> str:
    out: list[str] = []
    for line in lines:
        if line.strip() and not _HEADING.match(line):
            out.append(line.strip())
        elif out:
            break
    return " ".join(out)


def _items(lines: list[str]) -> list[dict]:
    """The list items of a section; its first paragraph when it has no list."""
    out: list[dict] = []
    indent, open_item = None, False
    for line in lines:
        m = _ITEM.match(line)
        if m and (indent is None or len(m[1]) <= indent):
            indent = len(m[1]) if indent is None else indent
            out.append({"text": m[3], "done": None if m[2] is None else m[2] != " "})
            open_item = True
        elif open_item and line.startswith(" ") and line.strip():
            out[-1]["text"] += " " + (m[3] if m else line.strip())
        else:
            open_item = False
    if not out and (text := _paragraph(lines)):
        out = [{"text": text, "done": None}]
    return [{"text": _clip(x["text"], MAX_ITEM), "done": x["done"]}
            for x in out if x["text"].strip()][:MAX_ITEMS]


def read_goal(body: str) -> dict | None:
    """``{"goal": str | None, "criteria": [{"text", "done"}]}`` from a
    message body, or None when it names no criteria."""
    lines = _outside_code(body or "")
    sections = _sections(lines)
    found = [items for rank in _CRITERIA for title, under in sections
             if rank.match(title) and (items := _items(under))]
    ticked = [items for items in found if any(x["done"] is not None for x in items)]
    if found:
        criteria = (ticked or found)[0]
    else:
        criteria = [{"text": _clip(m[1], MAX_ITEM), "done": None}
                    for line in lines if (m := _LINE.match(line.strip()))][:MAX_ITEMS]
    if not criteria:
        return None
    goal = next((p for title, under in sections
                 if re.match(r"^goal\b", title, re.I) and (p := _paragraph(under))), None)
    return {"goal": _clip(goal, MAX_GOAL) if goal else None, "criteria": criteria}


def own_goal(goal: object, acceptance: object) -> dict | None:
    """What a wake recorded with set_plan, in read_goal's shape. A
    criterion that starts with ``[x] `` is met."""
    text = _clip(goal, MAX_GOAL) if isinstance(goal, str) and goal.strip() else None
    criteria = []
    for raw in acceptance if isinstance(acceptance, list) else []:
        raw = str(raw).strip()
        box = _BOX.match(raw)
        words = _clip(raw[box.end():] if box else raw, MAX_ITEM)
        if words:
            criteria.append({"text": words, "done": box[1] != " " if box else None})
    if not text and not criteria:
        return None
    return {"goal": text, "criteria": criteria[:MAX_ITEMS]}
