# @scry.entry
# id: code.followup-message-title~95341d3c
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:commitments", "commitments", "topic:followup", "followup",
#        "topic:titles", "titles", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The title of a commitment whose message was sent with no subject (question
#   1024). For a file named "send" whose message has no heading, its first
#   naming line is the title (bold marks and "From:" lines left out). An auto-created followup starts with the wrapper heading
#   "# Followup: <inbox file name>", which repeats the file name, so 1,044
#   May 2026 commitments were titled "send". wrapped_title returns the title
#   of the message the followup holds instead: the subject of a header of its
#   own, else its "Subject:" first line, else its first "# " heading; None
#   when the followup is no wrapper or the message names itself no way, and the caller
#   then falls back as before (heading, then file name). Used by the
#   dashboard (core/followups.subject_from) and by `reflect followup list`.
#   Also: commitment title send, Followup wrapper heading, subject fallback.
# rationale: >
#   The dashboard and the CLI computed titles separately; one rule keeps them
#   from drifting.
# applies: >
#   changing how a commitment's title is computed, debugging a commitment
#   titled after its file name
# seeded_questions:
#   - "Why is a commitment titled 'send'?"
#   - "followup title from the message heading"
# @scry.entry.end
"""The title of the message an auto-created followup holds."""
from __future__ import annotations

import re

_STAMP = re.compile(r"^\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ-?")
# The first ---...--- block in a followup body: the embedded message's header.
_BLOCK = re.compile(r"(?m)^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
_SUBJECT = re.compile(r"^subject:[ \t]*(.+?)[ \t]*$", re.I)
# Lines that open a message without naming it.
_PREAMBLE = re.compile(r"^(from|to|date|at|kind|sent by):|^-{3,}$", re.I)
_SECTION = {"goal", "context", "summary", "background", "origin", "why"}
# A file named after the send command, not after the message.
_NAMELESS = "send"
# What the runtime appends after the message.
_AFTER_MESSAGE = re.compile(r"(?m)^## Progress[ \t]*$")


def _bare(name: str) -> str:
    """A file name or heading without its leading time stamps."""
    for _ in range(2):
        name = _STAMP.sub("", name).strip("-_ ")
    return name


def _is_wrapper(body: str, stem: str) -> bool:
    """The body's first "# " heading is "Followup:" and the file's own name."""
    for line in body.splitlines():
        if line.startswith("# "):
            head = line[2:].strip()
            if not head.lower().startswith("followup:"):
                return False
            rest = _bare(head[9:].strip())
            return bool(rest) and stem.endswith(rest)
    return False


def _unquote(s: str) -> str:
    s = s.strip()
    return s[1:-1].strip() if len(s) > 1 and s[0] == s[-1] and s[0] in "\"'" else s


def _message_title(message: str) -> str | None:
    """Subject or first "# " heading of a message's text."""
    message = message.lstrip("\n")
    # A message whose text opens with a header of its own.
    if message.startswith("---"):
        block = _BLOCK.match(message)
        if block:
            for line in block.group(1).splitlines():
                if m := _SUBJECT.match(line):
                    return _unquote(m.group(1)) or None
            message = message[block.end():].lstrip("\n")
    lines = message.splitlines()
    if lines and (m := _SUBJECT.match(lines[0])):
        return m.group(1)
    fenced = False
    for line in lines:
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith("# "):
            return line[2:].strip() or None
    return None


def _first_line(message: str) -> str | None:
    """The first line that names a message, without its Markdown marks."""
    for line in message.splitlines():
        s = line.strip()
        if not s or s.startswith((">", "```")) or _PREAMBLE.match(s):
            continue
        s = s.lstrip("#").replace("**", "").replace("`", "").strip()
        if s.lower().rstrip(":") in _SECTION or not s:
            continue
        return s if len(s) <= 120 else s[:119].rsplit(" ", 1)[0] + "\u2026"
    return None


def wrapped_title(body: str, stem: str) -> str | None:
    """The held message's title, when the followup (frontmatter removed) is
    an auto-created wrapper; else None."""
    held = _BLOCK.search(body)
    if not held or not _is_wrapper(body, stem):
        return None
    message = _AFTER_MESSAGE.split(body[held.end():], 1)[0]
    title = _message_title(message)
    if title is None and _bare(stem) == _NAMELESS:
        title = _first_line(message)
    return title
