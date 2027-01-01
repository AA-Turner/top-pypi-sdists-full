# @scry.entry
# id: code.plan-draw-diagram~e3c96605
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:plan", "plan", "topic:diagram", "diagram", "topic:plan-draw", "plan-draw", "scope:substrate", "kind:code", "code"]
# summary: >
#   Draws the layered diagram of a plan block (plan design section 9):
#   row 0 lists the units with no blockers, each later row groups its
#   units by identical blocker set as `ids <- blockers`, with notes
#   `[after R8]`, `[question 139]` and `[outside R4 of <plan title>]`,
#   wrapped at 74 columns. Row 0 ends with `(no blockers, can run at
#   once)`, or `(no blocking units in this plan)` when one of its units
#   waits on a question or on another plan. Also rewrites the diagram a
#   document keeps between its one pair of `<!-- plan-diagram -->`
#   markers, and gives `plan check` its `diagram_stale` warning. Also:
#   reflect plan draw, plan draw --write, draw_lines, stale diagram,
#   plan-diagram markers, exactly one pair, find_markers, layered
#   diagram, U6 <- U1 U5, row 0 text, notes hook for unit states.
# rationale: >
#   The diagram the originator is shown with a plan is written by code
#   from the block, so it cannot disagree with the units that are sent
#   (design.plan-format-and-dispatch~ca6b5fd3, build unit P10).
# applies: drawing a plan, embedding a plan diagram in a design, adding a note to a unit in the diagram, reading the diagram_stale warning
# seeded_questions:
#   - "How is the plan diagram generated?"
#   - "What does reflect plan draw --write replace?"
#   - "Why does plan check say diagram_stale?"
#   - "plan diagram notes after question outside"
# @scry.entry.end
"""The plan diagram (plan design section 9).

``draw_lines`` turns a parsed plan into the wrapped lines. The rows are
``plan.layers``: a unit sits on the row after its deepest blocker, and
only this plan's own ``blocked_by`` ids count. ``find_markers``,
``find_embedded`` and ``write_embedded`` work on the copy of the diagram
a document keeps between one pair of marker lines.
"""
from __future__ import annotations

import re
from typing import Mapping, Sequence

from agent.lib import plan as P

OPEN = "<!-- plan-diagram -->"
CLOSE = "<!-- /plan-diagram -->"
ROW0_NOTE = "(no blockers, can run at once)"
# Row 0's text when one of its units waits on a question or on a unit of
# another plan: the diagram cannot say that unit can run at once.
ROW0_WAITING = "(no blocking units in this plan)"
WIDTH = 74
INDENT = "  "

# A marker counts on a line of its own. Four spaces in front make it an
# indented code block, which is not read.
_OPEN_RE = re.compile(r"^ {0,3}" + re.escape(OPEN) + r"\s*$")
_CLOSE_RE = re.compile(r"^ {0,3}" + re.escape(CLOSE) + r"\s*$")


def _outside_title(resolver, doc_id: str) -> str:
    """The title of the plan in ``doc_id``, or the id when it cannot be
    read."""
    if resolver is None:
        return doc_id
    try:
        other = resolver(doc_id)
    except Exception:  # noqa: BLE001 - an unreadable plan is named by id
        return doc_id
    return (getattr(other, "title", "") or "").strip() or doc_id


def unit_notes(plan: P.Plan, uid: str, resolver=None) -> list[str]:
    """The notes of one unit, without brackets: one ``after`` note for
    all its ``lands_after`` ids, then one per question, then one per
    outside blocker."""
    u = plan.unit(uid)
    if u is None:
        return []
    live = {x.id for x in P.live_units(plan)}
    out: list[str] = []
    after = sorted({a for a in u.lands_after if a in live}, key=P._idkey)
    if after:
        out.append("after " + " ".join(after))
    out += [f"question {q}" for q in sorted(set(u.blocked_by_question))]
    out += [f"outside {unit} of {_outside_title(resolver, doc)}"
            for doc, unit in P.outside_blockers(plan, uid)]
    return out


def _wrap(pieces: Sequence[tuple[str, str]], width: int) -> list[str]:
    """Join ``(separator, text)`` pieces into lines of at most ``width``
    columns. A break replaces the separator; a text is never split."""
    out: list[str] = []
    line = None
    for sep, text in pieces:
        if line is None:
            line = text
        elif len(line) + len(sep) + len(text) <= width:
            line += sep + text
        else:
            out.append(line)
            line = INDENT + text
    if line is not None:
        out.append(line)
    return out


def draw_lines(plan: P.Plan, resolver=None, width: int = WIDTH,
               notes: Mapping[str, Sequence[str]] | None = None,
               row0_text: str | None = None) -> list[str]:
    """The diagram as lines. ``resolver`` (``plan.make_resolver(root)``)
    gives the title of a plan an outside blocker names. ``notes`` maps a
    unit id to more notes, drawn after the unit's own (a status view
    passes each unit's state). ``row0_text`` replaces the text row 0 ends
    with: a status view passes ROW0_WAITING, because a row 0 unit drawn
    as ``[landed]`` or ``[held]`` cannot "run at once". Raises ValueError
    on a cycle: check the plan first."""
    extra = notes or {}

    def atom(uid: str) -> str:
        ns = unit_notes(plan, uid, resolver) + list(extra.get(uid, ()))
        return " ".join([uid] + [f"[{n}]" for n in ns])

    lines: list[str] = []
    for depth, row in enumerate(P.layers(plan)):
        if not row:
            continue
        pieces: list[tuple[str, str]] = []
        if depth == 0:
            pieces = [(" ", atom(uid)) for uid in row]
            waits = any(plan.unit(uid).blocked_by_question
                        or P.outside_blockers(plan, uid) for uid in row)
            pieces.append(("   ", row0_text if row0_text is not None
                           else ROW0_WAITING if waits else ROW0_NOTE))
        else:
            groups: dict[tuple[str, ...], list[str]] = {}
            for uid in row:  # id order, so groups keep first-unit order
                groups.setdefault(tuple(P.blockers(plan, uid)),
                                  []).append(uid)
            last = len(groups) - 1
            for k, (bs, uids) in enumerate(groups.items()):
                tail = ["<- " + bs[0]] + list(bs[1:])
                if k != last:
                    tail[-1] += ";"
                texts = [atom(u) for u in uids] + tail
                pieces.append(("  " if k else " ", texts[0]))
                pieces += [(" ", t) for t in texts[1:]]
        lines += _wrap(pieces, width)
    return lines


def draw(plan: P.Plan, resolver=None) -> str:
    return "\n".join(draw_lines(plan, resolver))


# ── the copy a document keeps between the markers ───────────────────────
def find_markers(text: str) -> list[tuple[str, int]]:
    """Every marker line of the document in order, as ``("open" or
    "close", line number from 1)``. A marker inside a fenced block, in a
    sentence or indented as code is not one."""
    out: list[tuple[str, int]] = []
    ticks = None  # the fence we are inside, if any
    for i, ln in enumerate(text.split("\n")):
        if ticks is not None:
            if re.match(r"^" + ticks + r"`*\s*$", ln):
                ticks = None
            continue
        m = P.FENCE_RE.match(ln)
        if m:
            ticks = m.group(1)
        elif _OPEN_RE.match(ln):
            out.append(("open", i + 1))
        elif _CLOSE_RE.match(ln):
            out.append(("close", i + 1))
    return out


def find_embedded(text: str) -> tuple[int, int] | None:
    """``(index of the opening marker line, index of the closing marker
    line)`` over ``text.split("\\n")`` when the document holds exactly
    one pair of markers, the opening one first. None for no marker, half
    a pair, two pairs or a closing marker before the opening one."""
    marks = find_markers(text)
    if [k for k, _ in marks] != ["open", "close"]:
        return None
    return marks[0][1] - 1, marks[1][1] - 1


def describe_markers(text: str) -> str:
    """What marker lines the document holds, for the message of a
    refused ``--write``."""
    marks = find_markers(text)

    def part(kind: str, name: str) -> str:
        at = [str(n) for k, n in marks if k == kind]
        if not at:
            return f"no {name} line"
        return (f"{len(at)} {name} line{'s' if len(at) > 1 else ''} "
                f"(line {', '.join(at)})")

    return (f"found {part('open', f'`{OPEN}`')} and "
            f"{part('close', f'`{CLOSE}`')}")


def write_embedded(text: str, lines: Sequence[str]) -> str | None:
    """``text`` with the diagram between the markers replaced by
    ``lines`` in a fence with no info string; nothing else in the
    document changes. None when the document does not hold exactly one
    pair of markers."""
    found = find_embedded(text)
    if not found:
        return None
    src = text.split("\n")
    return "\n".join(src[:found[0] + 1] + ["```", *lines, "```"]
                     + src[found[1]:])


def stale_issue(plan: P.Plan, resolver=None) -> P.PlanIssue | None:
    """The ``diagram_stale`` warning of ``plan check``: the text between
    the one pair of markers differs from what ``--write`` would write.
    None when it is the same, and when the document does not hold
    exactly one pair."""
    found = find_embedded(plan.text)
    if not found:
        return None
    if write_embedded(plan.text, draw_lines(plan, resolver)) == plan.text:
        return None
    return P.PlanIssue(
        "diagram_stale", "the diagram between the plan-diagram markers "
        "is not the one the plan block gives; run `reflect plan draw "
        f"{plan.id} --write`", found[0] + 1)
