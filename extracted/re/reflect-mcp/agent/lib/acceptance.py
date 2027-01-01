# <!-- @scry.entry
# id: code.acceptance-checkbox-parser~c2e181a5
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:followup-close-gate"
#   - "followup-close-gate"
#   - "topic:acceptance"
#   - "acceptance"
#   - "topic:benchmark-reconciler"
#   - "benchmark-reconciler"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   The one parser for a followup's acceptance checklist. Reads every
#   "## Acceptance" section in a followup's text (a BOOT followup copies
#   the whole directive, so there are often two) and returns each
#   Markdown checkbox item with its checked state. Numbered lists and
#   prose are not items. Used by `reflect followup close` (the close
#   gate) and by the benchmark lifecycle reconciler (rule L6), so a
#   close that passes the gate is the close the reconciler scores
#   verified_done. Also: acceptance_items, unchecked_items,
#   parse_acceptance, _find_unchecked_acceptance, close gate, checkbox
#   parser, numbered Acceptance section, verified_done, L6.
# rationale: >
#   The close gate read only the first Acceptance section while the
#   reconciler read all of them, so a followup could close with
#   unchecked boxes and still score verified_done false. One shared
#   function removes the disagreement.
# applies: >
#   closing a followup, changing what counts as an acceptance item,
#   changing reconciler rule L6, parsing followup checklists
# seeded_questions:
#   - "Which parser does reflect followup close use for acceptance?"
#   - "Why did a followup close with unchecked acceptance boxes?"
#   - "acceptance checkbox parser shared gate reconciler"
# depends_on:
#   - "lesson.followup-close-gate-reads-first-acceptance-only~8b15f13d"
# @scry.entry.end -->
"""Shared parser for followup acceptance checklists.

Both the followup close gate (``agent/cli/ops/followup.py``) and the
benchmark lifecycle reconciler (``agent/runtime/benchmark/
bmk2_reconcile.py``) call :func:`acceptance_items`. Do not add a
second parser; extend this one.

Rules:

- A section starts at a heading line whose text, lowercased, starts
  with ``## acceptance`` and runs to the next line starting with ``#``.
  Every such section in the text is read.
- An item is a Markdown checkbox line: optional indent, ``-`` or
  ``*``, whitespace, then ``[ ]``, ``[x]`` or ``[X]``. Numbered lines
  and prose are not items.
- Text inside an untrusted-data block is not read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from agent.lib.untrusted import strip_blocks

CHECKBOX_RE = re.compile(r"^\s*[-*]\s+\[( |x|X)\]")
# What a box carries when the originator dropped its action item: it stays
# unticked and does not stop a close (directive 9a625e4d).
DROPPED_MARK = "(dropped by the originator"


@dataclass(frozen=True)
class AcceptanceItem:
    text: str  # the stripped line, as shown in a refusal
    checked: bool


def acceptance_items(text: str) -> list[AcceptanceItem]:
    """Every checkbox item in every ``## Acceptance`` section of text.

    A ``## Human acceptance`` section (the head of a commitment blocked on
    the originator, written by ``reflect followup block --needs``) counts
    too, so the close gate sees what the originator still has to do.
    """
    out: list[AcceptanceItem] = []
    inside = False
    for line in strip_blocks(text).splitlines():
        if line.startswith("#"):
            head = line.strip().lower()
            inside = head.startswith("## acceptance") or head.startswith("## human acceptance")
            continue
        if inside:
            m = CHECKBOX_RE.match(line)
            if m:
                out.append(AcceptanceItem(line.strip(), m.group(1) != " "))
    return out


def unchecked_items(text: str) -> list[str]:
    """The stripped text of every unchecked item, in file order. A box the
    originator dropped is left out: nobody has to do it."""
    return [i.text for i in acceptance_items(text)
            if not i.checked and DROPPED_MARK not in i.text]
