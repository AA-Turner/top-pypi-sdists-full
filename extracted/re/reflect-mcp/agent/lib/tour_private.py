# @scry.entry
# id: code.tour-private~d8101120
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   Tour mode's private-path rule, shared by the air feed exporter and
#   the work feed: PrivateRules.load(root).call_is_private(tool, input,
#   cwd) is true for the secrets folder, the finance folder, the
#   negotiations repo, key and .env files, config additions and `reflect
#   secret`; such a wake is dropped from the feed until it ends. Also:
#   PrivateRules, path_is_private, command_is_private, private_paths,
#   ConfigError.
# rationale: >
#   Both tour feeds must drop a wake on the same rule, so the rule is
#   written once.
# applies: >
#   adding a private path, building a tour feed, asking why a wake was
#   dropped from /tour
# seeded_questions:
#   - "Which paths drop a wake from the tour feed?"
#   - "tour private path rule call_is_private"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Tour mode's private-path rule, shared by the air feed and the work feed.

A wake that reads or writes a private path (the secrets folder, the
finance folder, the negotiations repo, key and .env files, whatever
``agent/runtime/tour.yaml`` adds) or runs ``reflect secret`` is dropped
from the feed until it ends (design.tour-mode-stream~125687f0).

    rules = PrivateRules.load(project_root)
    rules.call_is_private("Bash", {"command": "..."}, cwd) -> bool

The built-in list always applies; the config only adds to it. A config
that exists and cannot be read raises, so the caller publishes nothing.
"""
from __future__ import annotations

import os
import re
import shlex
from pathlib import Path

import yaml

CONFIG_REL = Path("agent") / "runtime" / "tour.yaml"

DEFAULT_PRIVATE_PATHS = (
    "agent/secrets",
    "/mnt/ext/finances",
    "~/.acp/projects/negotiations",
    "~/.acp/projects/negotiations-wt",
    "agent/projects/negotiations",
    "~/.acp/projects/str-finance-analysis",
    "agent/projects/str-finance-analysis",
    "~/.ssh",
    "~/.aws",
)
# Fragments that name a private place however the rest of the path is
# spelled (a worktree copy, a variable in front of it).
DEFAULT_MARKERS = (
    "agent/secrets",
    "REFLECT_SECRETS_DIR",
    "ext/finances",
    "projects/negotiations",
    "negotiations-wt",
    "projects/str-finance",
)
_SECRET_NAME = re.compile(
    r"^(\.env(\.(?!example$|sample$|template$)[\w.-]+)?|\.dev\.vars(\.[\w-]+)?"
    r"|\.netrc|[\w.-]+\.pem|id_(rsa|ed25519)(\.pub)?)$"
)
_REFLECT_SECRET = re.compile(r"\breflect\s+(?:--?[\w-]+(?:[ =][^\s-]\S*)?\s+)*secret\b")
_PATH_KEYS = ("file_path", "path", "notebook_path", "cwd", "project_root", "file")


class ConfigError(Exception):
    """The tour config exists but cannot be used."""


def load_raw(project_root: Path) -> dict | None:
    """The config mapping, or None when there is no config file."""
    path = Path(project_root) / CONFIG_REL
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ConfigError(f"cannot parse {path}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} is not a mapping")
    return data


def string_list(data: dict, key: str) -> list[str]:
    value = data.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise ConfigError(f"{key} must be a list of strings")
    return value


def absolute(path: str, base: Path) -> str:
    """``path`` as a normalised absolute path (symlinks not followed)."""
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(str(base), path)
    return os.path.normpath(path)


def is_within(path: str, root: str) -> bool:
    return path == root or path.startswith(root.rstrip("/") + "/")


def shell_tokens(line: str) -> list[str] | None:
    """One line's tokens with ``; && || | > <`` split out; None if unbalanced."""
    lex = shlex.shlex(line, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        return list(lex)
    except ValueError:
        return None


class PrivateRules:
    def __init__(self, project_root: Path, extra_paths: list[str] | None = None):
        self.root = Path(os.path.realpath(project_root))
        paths = set()
        for p in (*DEFAULT_PRIVATE_PATHS, *(extra_paths or ())):
            a = absolute(p, self.root)
            paths.add(a)
            paths.add(os.path.realpath(a))
        self.paths = tuple(sorted(paths))
        extra = [p for p in (extra_paths or ()) if "/" in p]
        self.markers = (*DEFAULT_MARKERS, *(p.lstrip("~").strip("/") for p in extra))

    @classmethod
    def load(cls, project_root: Path) -> "PrivateRules":
        data = load_raw(project_root) or {}
        return cls(project_root, string_list(data, "private_paths"))

    def path_is_private(self, path: str, cwd: str | Path | None = None) -> bool:
        if not path:
            return False
        full = absolute(path, Path(cwd) if cwd else self.root)
        for cand in (full, os.path.realpath(full)):
            if _SECRET_NAME.match(os.path.basename(cand)):
                return True
            if any(is_within(cand, p) for p in self.paths):
                return True
            if any(f"/{m}/" in cand + "/" for m in self.markers if "/" in m):
                return True
        return False

    def text_mentions_private(self, text: str) -> bool:
        """Whether a command line or an output names a private place."""
        return bool(_REFLECT_SECRET.search(text)) or any(
            m in text for m in self.markers
        )

    def command_is_private(self, command: str, cwd: str | Path | None = None) -> bool:
        if self.text_mentions_private(command):
            return True
        here = str(cwd or self.root)
        for line in command.splitlines():
            tokens = shell_tokens(line)
            if tokens is None:
                tokens = re.split(r"[\s'\";|&<>()=]+", line)
            previous = ""
            for token in tokens:
                for part in {token, token.rpartition("=")[2]}:
                    if not part or part.startswith("-") or len(part) > 1000:
                        continue
                    if self.path_is_private(part, here) or self.path_is_private(part):
                        return True
                if previous == "cd":
                    here = absolute(token, Path(here))
                previous = token
        return False

    def call_is_private(
        self, tool_name: str, tool_input: object, cwd: str | Path | None = None
    ) -> bool:
        """Whether this tool call drops its wake from the feed."""
        if not isinstance(tool_input, dict):
            return True
        if tool_name == "Bash":
            command = tool_input.get("command")
            if not isinstance(command, str):
                return True
            return self.command_is_private(command, cwd)
        if "secret" in tool_name.lower() and tool_name.startswith("mcp__"):
            return True
        keys = list(_PATH_KEYS)
        if tool_name == "Glob":
            keys.append("pattern")
        if tool_name == "Grep":
            keys.append("glob")
        for key in keys:
            value = tool_input.get(key)
            if isinstance(value, str) and (
                self.path_is_private(value, cwd) or self.path_is_private(value)
            ):
                return True
        return False
