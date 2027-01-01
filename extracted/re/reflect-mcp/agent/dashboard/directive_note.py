# <!-- @scry.entry
# id: code.directive-note~090fc9e2
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:ask-ledger"
#   - "ask-ledger"
#   - "topic:directives"
#   - "directives"
#   - "topic:control-loop"
#   - "control-loop"
#   - "scope:dashboard"
#   - "dashboard"
#   - "R14"
# summary: >
#   directives_of(name, input) reads the directives one tool call sends
#   to a track from the tool's whole input: the track MCP tool with
#   action send, or one or more `reflect track send <track>` in a shell
#   command. It returns `[{track, subject}]`. The control loop calls it
#   where it builds a tool event (control_loop._tool_event) and puts the
#   result on the event as `directives`, because the event's `input` is
#   JSON text cut at 500 characters and a send with a body is longer.
#   The ask job (voice_page._note_directive) and the reflect chat turn
#   (reflect_chat) copy the event's `directives` into the ledger row.
#   Unit R14 of the running context design. Also: directive recorder,
#   ledger directives, track send subject, tool event directives,
#   directives_of, reflect track send regex, _note_directive.
# rationale: >
#   Until R14 the recorder read the cut text as if it were a dict, raised
#   and dropped the error, so no ledger row ever held a directive.
# applies: >
#   changing a tool event, adding a way to send a directive, changing
#   what the ledger keeps of a directive
# seeded_questions:
#   - "Where are the directives an ask sent read from a tool call?"
#   - "Why does a tool event carry a directives field?"
#   - "directives_of track send subject"
# implements: ["design.running-context-page-final~5c45e304#R14"]
# @scry.entry.end -->
"""The directives a tool call sends to a track, read from its whole input."""
from __future__ import annotations

import re

SUBJECT_MAX = 200

_SEND_RE = re.compile(r"reflect\s+track\s+send(?=\s)")
_HEREDOC_RE = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1")
_VALUE = r"""(?:"(?:\\.|[^"\\])*"|'[^']*'|[^\s"';&|<>]+)"""
# One argument of a send: an option with its value (every option of `track
# send` takes one), or a bare or quoted track name.
_ARG_RE = re.compile(r"""\s*(?:--?[A-Za-z][\w-]*(?:=|\s+)%s|(["']?)([A-Za-z0-9_][A-Za-z0-9_.-]*)\1(?=$|[\s;&|)<>]))""" % _VALUE)
_OPTIONS_RE = re.compile(r"(?:\s*--?[A-Za-z][\w-]*(?:=|\s+)%s)*" % _VALUE)
_OPTION_RE = r"--%s[ =]+(?:\"([^\"]*)\"|'([^']*)'|(\S+))"
_SUBJECT_RE = re.compile(_OPTION_RE % "subject")
_SUMMARY_RE = re.compile(_OPTION_RE % "summary")
_BODY_RE = re.compile(r"\s+(?:\"([^\"]*)\"|'([^']*)')")


def _first_line(text) -> str:
    """The first line of a message body that says something, without a heading's hashes."""
    for line in str(text or "").splitlines():
        line = line.strip().lstrip("#").strip()
        if line:
            return line
    return ""


def _group(match) -> str:
    return next((g for g in (match.groups() if match else ()) if g), "")


def _mask(cmd: str) -> str:
    """``cmd``, same length, with the inside of quoted strings, heredoc
    bodies and comments blanked: what is left is what the shell runs, so
    a send named in a message body is not read as a send."""
    out = list(cmd)

    def blank(a: int, b: int) -> None:
        out[a:b] = [c if c == "\n" else " " for c in out[a:b]]

    for hit in _HEREDOC_RE.finditer(cmd):
        start = cmd.find("\n", hit.end())
        end = start >= 0 and re.compile(r"^[ \t]*%s[ \t]*$" % hit.group(2), re.M).search(cmd, start + 1)
        if end:
            blank(start + 1, end.start())
    text, quote, opened, i = "".join(out), "", 0, 0
    while i < len(text):
        c = text[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote:
            if c == quote:
                blank(opened, i)
                quote = ""
        elif c in "\"'":
            quote, opened = c, i + 1
        elif c == "#" and (i == 0 or text[i - 1] in " \t\n;&|("):
            stop = text.find("\n", i)
            stop = len(text) if stop < 0 else stop
            blank(i, stop)
            i = stop
            continue
        i += 1
    if quote:
        blank(opened, len(text))
    return "".join(out)


def _option(regex, flag: str, cmd: str, shell: str, a: int, b: int) -> str:
    """The value of ``flag`` given to the send in ``cmd[a:b]``; a flag
    written inside a quoted body is not one."""
    at = shell.find(flag, a, b)
    return _group(regex.match(cmd, at)) if at >= 0 else ""


def _shell_sends(cmd: str) -> list[dict]:
    cmd = cmd.replace("\\\n", "  ")  # a continued line is one line
    shell = _mask(cmd)
    out = []
    hits = list(_SEND_RE.finditer(shell))
    for i, hit in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(cmd)
        pos, track = hit.end(), ""
        while not track:
            arg = _ARG_RE.match(cmd, pos, end)
            if not arg:
                break
            track, pos = arg.group(2) or "", arg.end()
        if not track:
            continue
        pos = _OPTIONS_RE.match(cmd, pos, end).end()  # options may stand before the body
        subject = (_option(_SUBJECT_RE, "--subject", cmd, shell, hit.end(), end)
                   or _first_line(_group(_BODY_RE.match(cmd[pos:end])))
                   or _option(_SUMMARY_RE, "--summary", cmd, shell, hit.end(), end))
        out.append({"track": track, "subject": subject})
    return out


def directives_of(name, inp) -> list[dict]:
    """The directives the tool call ``name`` with input ``inp`` sends:
    ``[{track, subject}]``, in the order sent. The subject is the one
    given; with none given it is the first line of the message, as the
    sender derives it, and failing that the summary. Never raises."""
    try:
        if not isinstance(inp, dict):
            return []
        name = str(name or "")
        found: list[dict] = []
        if name.endswith("track") and inp.get("action") == "send":
            track = str(inp.get("track") or inp.get("to") or "")
            subject = str(inp.get("subject") or "") or _first_line(inp.get("message")) or str(inp.get("summary") or "")
            found = [{"track": track, "subject": subject}]
        elif name == "Bash":
            found = _shell_sends(str(inp.get("command") or ""))
        return [{"track": d["track"], "subject": d["subject"][:SUBJECT_MAX]} for d in found if d["track"]]
    except Exception:  # noqa: BLE001 - reading a tool call never breaks a turn
        return []
