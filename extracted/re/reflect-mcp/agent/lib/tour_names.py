# @scry.entry
# id: code.tour-names~bb79eaa0
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   Names the tool or program on tour mode's "working" line, from the
#   working_names list in agent/runtime/tour.yaml. The name is copied from
#   the list, never from the transcript: no arguments, paths or output.
#   Also: WorkingNames, unit U9, question 1457, question 1460, "Working:
#   python3", "Working: reflect track send", activity name, heredoc body
#   never read.
# rationale: >
#   A model writes the first word of a command, and it can be a script
#   named after a customer, so only a listed name may reach a viewer.
# applies: >
#   asking why the "working" line shows no name, adding a tool or program
#   to working_names, changing how a shell command is read for its name
# seeded_questions:
#   - "Which tool and program names air on /tour?"
#   - "Why does the tour working line show no program name?"
#   - "tour working_names shell parser"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""The name on tour mode's "working" line (design.tour-mode-stream~125687f0,
"Tool and program names on the "working" line").

What cannot be read gives no name.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from agent.lib.tour_private import ConfigError, string_list

# Words that say nothing of what runs: the next segment decides.
_SKIPPED = {"cd", "export", "set", "echo", "printf", "true"}
_ASSIGN = re.compile(r"^[A-Za-z_]\w*\+?=")
_QUOTED = re.compile(r"[\"'`]|\$\(")
_FD_COPY = re.compile(r"\d*[<>]&\s*\d*-?|&>>?")
_SEPARATOR = re.compile(r"&&|\|\||[;|&]")
_UV_FLAGS = {"-q", "--quiet", "--no-sync", "--frozen", "--locked"}
_SKIP = object()


def _left_open(line: str) -> bool:
    """Whether a quote, a backtick or ``$(`` of the line runs on past it, so
    the lines below are text and not commands."""
    quote, depth, i = "", 0, 0
    while i < len(line):
        c = line[i]
        if c == "\\" and quote != "'":
            i += 2
            continue
        if quote and c == quote:
            quote = ""
        elif quote != "'" and line.startswith("$(", i):
            depth, i = depth + 1, i + 2
            continue
        elif not quote:
            if c == "#" and (i == 0 or line[i - 1] in " \t;"):
                break
            if c in "\"'`":
                quote = c
            elif depth and c in "()":
                depth += 1 if c == "(" else -1
        i += 1
    return bool(quote) or depth > 0


@dataclass(frozen=True)
class WorkingNames:
    #: full tool name -> the actions that may follow it
    tools: dict[str, frozenset[str]] = field(default_factory=dict)
    programs: frozenset[str] = frozenset()
    #: program -> the subcommands ("log", "track send") that may follow it
    subcommands: dict[str, frozenset[str]] = field(default_factory=dict)

    @classmethod
    def from_config(cls, data: object) -> "WorkingNames":
        if data is None:
            return cls()
        if not isinstance(data, dict):
            raise ConfigError("working_names must be a mapping")

        def lists(key: str) -> dict[str, frozenset[str]]:
            entries = data.get(key) or {}
            if not isinstance(entries, dict):
                raise ConfigError(f"working_names.{key} must be a mapping")
            return {str(k): frozenset(string_list(entries, k)) for k in entries}

        return cls(lists("tools"), frozenset(string_list(data, "programs")),
                   lists("subcommands"))

    def tool(self, name: str, args: object) -> str | None:
        """A listed tool without its server, or ``reflect <tool> <action>``
        for a listed action. No other argument is read."""
        actions = self.tools.get(name)
        if actions is None:
            return None
        label = name.split("__")[-1]
        action = args.get("action") if actions and isinstance(args, dict) else None
        if isinstance(action, str) and action in actions:
            return f"reflect {label.replace('_', '-')} {action}"
        return label

    def command(self, command: str) -> str | None:
        """The listed program a shell command runs first, or None."""
        text = command.split("<<", 1)[0].replace("\\\n", " ")  # no heredoc body
        for line in text.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            quoted = _QUOTED.search(line)
            head = line if quoted is None else line[: quoted.start()]
            segments = _SEPARATOR.split(_FD_COPY.sub(" ", head))
            for i, segment in enumerate(segments):
                words = segment.split()
                if not words and quoted is not None and i == len(segments) - 1:
                    return None  # the program itself is quoted or substituted
                found = self._segment(words)
                if found is not _SKIP:
                    return found
            if _left_open(line):
                return None
        return None

    def _segment(self, words: list[str]):
        while words and _ASSIGN.match(words[0]):
            words = words[1:]
        if not words:
            return _SKIP
        word = re.split(r"[<>]", words[0])[0]
        if word in _SKIPPED:
            return _SKIP
        if "$" in word or "://" in word:
            return None
        name, rest = os.path.basename(word), words[1:]
        if name == "timeout":
            while rest and rest[0].startswith("-"):
                rest = rest[2 if rest[0] in ("-k", "-s", "--kill-after", "--signal") else 1:]
            return self._segment(rest[1:]) if rest[1:] else None
        if name == "uv" and rest[:1] == ["run"]:
            rest = rest[1:]
            while rest and rest[0] in _UV_FLAGS:
                rest = rest[1:]
            if not rest or rest[0].startswith("-"):
                return None
            return self._segment(rest)
        if name not in self.programs:
            return None
        listed = self.subcommands.get(name)
        if not listed:
            return name
        while name == "git" and rest and rest[0] in ("-C", "-c"):
            rest = rest[2:]
        for count in (2, 1):
            phrase = " ".join(rest[:count])
            if len(rest) >= count and phrase in listed:
                return f"{name} {phrase}"
        return name
