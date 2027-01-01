# @scry.entry
# id: code.tour-command~b89a2533
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   Tour mode's reading of one Bash command: whether the line and its
#   output may air, its activity word and the shell folder afterwards.
#   Only listed programs over public paths air; variables, substitution,
#   heredocs, git and unknown programs are held. Also: read_command,
#   air_programs, next_cwd, touches_private_repo, activity word.
# rationale: >
#   Command output is the easiest way for private text to reach a
#   stream, so only a command code can read airs.
# applies: >
#   asking why a command did not air, adding a program to air_programs,
#   changing activity words
# seeded_questions:
#   - "Why was my command held back from the tour feed?"
#   - "tour bash command parsing air_programs"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Tour mode's reading of one Bash command.

``read_command`` says whether the command line and its output may air,
which activity word it is, and where the shell is afterwards. A command
this code cannot parse does not air (design.tour-mode-stream~125687f0).
"""
from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass
from pathlib import Path

from agent.lib.tour_marks import Marks
from agent.lib.tour_private import absolute, shell_tokens

_UNPARSEABLE = re.compile(r"\$\(|`|<<|<\(|>\(|\$[A-Za-z_{@*#?0-9]|\beval\b|\bexec\b|\bsource\b")
_SEPARATORS = {";", "&&", "||", "|", "&", "|&"}
_REDIRECTS = {">", ">>", "<", "&>", ">&", "&>>"}
_ASSIGN = re.compile(r"^[A-Za-z_]\w*=")
# Programs that build or test: they may run at a repo's root.
_ROOT_OK = {"pytest", "ruff", "mypy", "tsc", "vitest", "reflect-land",
            "reflect-ui-build", "echo", "printf", "true", "false", "sleep"}
# Programs that read the whole folder when no path is named.
_READS_CWD = {"ls", "find", "rg", "grep"}
_TEST = re.compile(r"\b(pytest|vitest|unittest|npm (run )?test|reflect-land\s+pretest)\b")
_WAIT = re.compile(r"^\s*(sleep\b|for .*sleep|while .*sleep|until .*sleep)")
_COMMIT = re.compile(r"\bgit\b[^;&|]*\bcommit\b|\breflect-land\b(?!\s+(pretest|status|stats))")
_SEARCH = re.compile(r"^\s*(cd\s+\S+\s*(&&|;)\s*)?(rg|grep|find|git grep)\b")
_READ = re.compile(r"^\s*(cd\s+\S+\s*(&&|;)\s*)?(cat|head|tail|sed -n|ls|wc)\b")


@dataclass
class Command:
    airs: bool
    word: str
    cwd: str | None  # None: unknown


def activity_word(command: str) -> str:
    if _TEST.search(command):
        return "testing"
    if _COMMIT.search(command):
        return "committing"
    if _WAIT.search(command):
        return "waiting"
    if _SEARCH.search(command):
        return "searching"
    if _READ.search(command):
        return "reading"
    return "working"


def next_cwd(command: str, cwd: str | None) -> str | None:
    """Where the shell is after ``command``; None when it cannot be told."""
    for line in command.splitlines():
        if not re.search(r"(^|[;&|(]\s*)(cd|pushd|popd)\b", line):
            continue
        for m in re.finditer(r"(^|[;&|(]\s*)(cd|pushd|popd)\b\s*([^;&|)\n]*)", line):
            target = m.group(3).strip().strip("'\"")
            if (m.group(2) != "cd" or not target or "$" in target or "`" in target
                    or "*" in target or "(" in m.group(1)
                    or (cwd is None and not target.startswith(("/", "~")))):
                cwd = None
                continue
            path = absolute(target, Path(cwd or "/"))
            cwd = path if os.path.isdir(path) else None
    return cwd


def _program(words: list[str]) -> tuple[str, list[str]] | None:
    """(program name, arguments) of one segment, wrappers unwrapped."""
    while words and _ASSIGN.match(words[0]):
        words = words[1:]
    while words:
        name = os.path.basename(words[0])
        rest = words[1:]
        if name == "timeout" and rest:
            words = rest[1:]
        elif name in ("uv", "npx", "nice") and rest:
            if name == "uv":
                if rest[0] != "run":
                    return None
                rest = rest[1:]
            words = rest
        elif name in ("python", "python3"):
            if len(rest) >= 2 and rest[0] == "-m" and rest[1] in ("pytest", "py_compile"):
                return "pytest", rest[2:]
            return None
        elif name in ("npm", "pnpm"):
            if rest and (rest[0] == "test" or rest[:2] in (["run", "test"], ["run", "build"])):
                return "vitest", []
            return None
        else:
            return name, rest
    return None


def _segments(tokens: list[str]) -> list[tuple[str, list[str], list[str]]] | None:
    """[(separator before, words, redirect targets)], or None for shapes this
    cannot read."""
    out, words, targets = [], [], []
    redirect = dup = False
    before = ""
    for token in tokens:
        if token in _SEPARATORS:
            out.append((before, words, targets))
            words, targets, redirect, before = [], [], False, token
        elif token in _REDIRECTS:
            if words and words[-1].isdigit():
                words.pop()
            redirect, dup = True, token == ">&"
        elif set(token) <= set("();<>|&"):
            return None
        elif redirect:
            if not (dup and token.isdigit()):  # 2>&1 names no file
                targets.append(token)
            redirect = False
        else:
            words.append(token)
    out.append((before, words, targets))
    return [s for s in out if s[1] or s[2]]


def _named_paths(program: str, args: list[str], cwd: str) -> list[str] | None:
    """The arguments that name files or folders; None when one is unclear."""
    paths = []
    if program == "find":
        if any(a.startswith(("-exec", "-ok", "-fprint", "-fls")) for a in args):
            return None
        first = next((i for i, a in enumerate(args)
                      if a.startswith(("-", "(", "!"))), len(args))
        return args[:first]
    # The first plain argument of these is a pattern or script, not a file,
    # unless an option already gave it.
    pattern_next = program in ("grep", "rg", "sed", "tr") and not any(
        a.startswith(("--files", "--regexp", "--file", "--expression"))
        or re.match(r"^-[A-Za-z]*[ef]$", a) for a in args)
    for arg in args:
        if program in ("echo", "printf"):
            if "/" in arg and os.path.exists(absolute(arg, Path(cwd))):
                paths.append(arg)
            continue
        if arg.startswith("-"):
            value = arg.partition("=")[2]
            if "/" in value:
                paths.append(value)
            continue
        if pattern_next:
            pattern_next = False  # the search pattern or sed script
            continue
        if arg.isdigit() or arg in ("{}", "+", ";"):
            continue
        base = arg.split("::", 1)[0]
        if "/" in base or base in (".", "..") or "." in base \
                or os.path.exists(absolute(base, Path(cwd))):
            paths.append(base)
    return paths


def _path_ok(marks: Marks, path: str, cwd: str, track_public: bool) -> bool:
    if path == "/dev/null":
        return True
    if any(c in path for c in "*?["):
        prefix = path[: min(i for i in (path.find(c) for c in "*?[") if i >= 0)]
        folder = os.path.dirname(prefix) or "."
        if marks.path_airs(folder, cwd, track_public, folder=True) is None:
            return False
        matched = glob.glob(absolute(path, Path(cwd)))[:200]
        return all(marks.path_airs(m, cwd, track_public) for m in matched)
    return marks.path_airs(path, cwd, track_public) is not None


def _line_airs(marks: Marks, line: str, cwd: str, track_public: bool,
               named: list[str]) -> str | None:
    """The shell's folder after the line, or None when the line may not air.
    Paths the line names are added to ``named``."""
    tokens = shell_tokens(line)
    segments = None if tokens is None else _segments(tokens)
    if segments is None:
        return None
    for before, words, targets in segments:
        if words and words[0] == "cd":
            if len(words) != 2:
                return None
            cwd = absolute(words[1], Path(cwd))
            if not marks.cwd_is_public(cwd, track_public):
                return None
            continue
        found = _program(words)
        if found is None:
            return None
        program, args = found
        if program not in marks.air_programs:
            return None
        if not marks.cwd_is_public(cwd, track_public):
            return None
        paths = _named_paths(program, args, cwd)
        if paths is None or not all(_path_ok(marks, p, cwd, track_public) for p in (*paths, *targets)):
            return None
        named.extend(paths)
        piped_input = program in ("grep", "rg") and before in ("|", "|&")
        if (program in _READS_CWD and not paths and not piped_input
                and marks.path_airs(cwd, cwd, track_public, folder=True) is None):
            return None
    return cwd


def read_command(marks: Marks, command: str, cwd: str | None,
                 track_public: bool) -> Command:
    after = next_cwd(command, cwd)
    word = activity_word(command)
    here = cwd
    airs = (
        here is not None
        and not _UNPARSEABLE.search(command)
        and not marks.mentions_data(command)
        and not marks.private.command_is_private(command, here)
    )
    named: list[str] = []
    if airs:
        for line in command.replace("\\\n", " ").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            here = _line_airs(marks, line, here, track_public, named)
            if here is None:
                airs = False
                break
    # Every wake starts at the checkout's root, so a command run there by
    # an unmarked track is from the public repo only when it names a path.
    if airs and not track_public and not named \
            and os.path.realpath(cwd) == str(marks.project_root):
        airs = False
    return Command(airs, word, after)


def touches_private_repo(marks: Marks, command: str, cwd: str | None) -> bool:
    """Whether the command runs in or names a private repo."""
    here = cwd or str(marks.project_root)
    if marks.in_private_repo(here):
        return True
    for word in re.split(r"[\s'\";|&<>()=]+", command):
        if ("/" in word or word.startswith("..")) and len(word) < 1000 \
                and marks.in_private_repo(word, here):
            return True
    after = next_cwd(command, here)
    return after is not None and marks.in_private_repo(after)
