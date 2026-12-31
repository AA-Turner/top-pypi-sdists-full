"""A chat opened as conversation: each run of activity (commands, their errors, machine notes) is one line that says where it is."""

from __future__ import annotations

from collections.abc import Collection

from .....foundation.transcripts.line_kinds import Label, LabeledLine, LineKind, label_lines


def fold_activity(lines: list[str], *, start: int, breaks: Collection[int] = ()) -> list[str | None]:
    """`lines` as a page reads them from line `start` on: a run of activity is one line in place of its first, and None
    for the rest, so an entry's position is still its line number in the chat.

    `breaks`: lines a run stops before (where a day starts), so each day keeps its own commands."""
    shown: list[str | None] = list(lines)
    labeled = label_lines(lines)
    index = start - 1
    while index < len(lines):
        if labeled[index].kind is not LineKind.ACTIVITY:
            index += 1
            continue
        end = index + 1
        while end < len(lines) and labeled[end].kind is LineKind.ACTIVITY and end + 1 not in breaks:
            end += 1
        # The blank lines around a run separate messages: they stay, and a run of nothing else is not activity.
        filled = [number for number in range(index, end) if lines[number].strip()]
        if filled:
            first, last = filled[0], filled[-1]
            shown[first] = _describe_run(labeled[first : last + 1], first + 1)
            shown[first + 1 : last + 1] = [None] * (last - first)
        index = end
    return shown


def _describe_run(run: list[LabeledLine], first_line: int) -> str:
    """`[14 commands, lines 340-391]`. A block that opens above the run (the page starts inside it) counts as one."""
    blocks = [line.label for position, line in enumerate(run) if line.is_opening or position == 0]
    # A command is its TOOL_USE; an error on its own is the command said earlier.
    count = blocks.count(Label.TOOL_USE) or blocks.count(Label.TOOL_RESULT)
    noun = "command" if count else "machine note"
    count = count or len(blocks)
    last_line = first_line + len(run) - 1
    where = f"line {first_line}" if last_line == first_line else f"lines {first_line}-{last_line}"
    return f"[{count} {noun}{'' if count == 1 else 's'}, {where}]"
