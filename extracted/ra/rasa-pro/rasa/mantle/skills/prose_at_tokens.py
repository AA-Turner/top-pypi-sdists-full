"""Shared ``@skill`` / ``@block`` / ``@tool`` token patterns for skill.md prose."""

from __future__ import annotations

import re

# One-segment tokens; extra path segments are incomplete lookalikes.
COMPLETE_PROSE_SKILL_REF_PATTERN = re.compile(
    r"(?<![\w])@skill\.([\w-]+)(?![\w-])(?!\.[\w-])"
)
INCOMPLETE_PROSE_SKILL_LOOKALIKE_PATTERN = re.compile(
    r"(?<![\w])@skill(?:\.[\w-]+)*(?![\w-])"
)
COMPLETE_PROSE_BLOCK_REF_PATTERN = re.compile(
    r"(?<![\w])@block\.([\w-]+)(?![\w-])(?!\.[\w-])"
)
INCOMPLETE_PROSE_BLOCK_LOOKALIKE_PATTERN = re.compile(
    r"(?<![\w])@block(?:\.[\w-]+)*(?![\w-])"
)
COMPLETE_PROSE_TOOL_REF_PATTERN = re.compile(
    r"(?<![\w])@tool\.([\w-]+)(?![\w-])(?!\.[\w-])"
)
INCOMPLETE_PROSE_TOOL_LOOKALIKE_PATTERN = re.compile(
    r"(?<![\w])@tool(?:\.[\w-]+)*(?![\w-])"
)

_SEGMENT = r"\.[\w-]+"
_SEGMENT_END = r"(?![\w-])(?!\.[\w-])"


def incomplete_at_reference_pattern(
    prefix: str, segments: int, *, flag_glued_bare_prefix: bool = False
) -> str:
    """Return a regex source that matches an incomplete ``@<prefix>`` token.

    A token is complete when exactly *segments* ``.<id>`` segments follow the
    prefix. This source matches the tokens that have fewer or more segments.
    It uses only syntax that Python ``re`` and JavaScript regular expressions
    share, so the JSON Schema for the skill body can carry it.

    Args:
        prefix: Token name without the ``@``, for example ``"skill"``.
        segments: Number of ``.<id>`` segments a complete token carries.
        flag_glued_bare_prefix: Also match the bare prefix when word characters
            follow it, as in ``@memory_slot``. The ``@memory`` lookalike in the
            runtime has no trailing word boundary, so it rejects these; the
            ``@skill`` / ``@block`` / ``@tool`` lookalikes do not.

    Returns:
        The regex source, unanchored.
    """
    bare_end = r"(?!\.[\w-])" if flag_glued_bare_prefix else _SEGMENT_END
    fewer = [
        rf"(?:{_SEGMENT}){{{count}}}{_SEGMENT_END}" if count else bare_end
        for count in range(segments)
    ]
    more = rf"(?:{_SEGMENT}){{{segments + 1},}}(?![\w-])"
    alternatives = "|".join([*fewer, more])
    return rf"(?<![\w])@{prefix}(?:{alternatives})"


def collect_complete_prose_tool_reference_names(prose: str) -> list[str]:
    """Return unique ``@tool.<name>`` names in *prose* (first-seen order)."""
    seen: set[str] = set()
    names: list[str] = []
    for match in COMPLETE_PROSE_TOOL_REF_PATTERN.finditer(prose):
        name = match.group(1)
        if name in seen:
            continue
        seen.add(name)
        names.append(name)
    return names


def collect_incomplete_prose_at_tokens(prose: str) -> list[str]:
    """Collect unique incomplete ``@skill`` / ``@block`` / ``@tool`` lookalikes.

    Returns token strings (e.g. ``@skill``, ``@tool.foo.bar``) in first-seen
    order. Well-formed one-segment tokens are excluded.
    """
    seen: set[str] = set()
    incomplete: list[str] = []
    positioned: list[tuple[int, str]] = []
    for complete_pattern, lookalike_pattern in (
        (COMPLETE_PROSE_SKILL_REF_PATTERN, INCOMPLETE_PROSE_SKILL_LOOKALIKE_PATTERN),
        (COMPLETE_PROSE_BLOCK_REF_PATTERN, INCOMPLETE_PROSE_BLOCK_LOOKALIKE_PATTERN),
        (COMPLETE_PROSE_TOOL_REF_PATTERN, INCOMPLETE_PROSE_TOOL_LOOKALIKE_PATTERN),
    ):
        for match in lookalike_pattern.finditer(prose):
            token = match.group(0)
            if complete_pattern.fullmatch(token):
                continue
            positioned.append((match.start(), token))
    for _, token in sorted(positioned, key=lambda item: item[0]):
        if token in seen:
            continue
        seen.add(token)
        incomplete.append(token)
    return incomplete
