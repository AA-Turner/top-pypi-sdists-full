"""The one reader of reflect.env, and its one precedence order.

First wins:

    process environment
    <project>/reflect.env     (only for a setting asked for a repo)
    agent/runtime/reflect.env
    the caller's default

"Process environment" means a value a person or a parent process set. A
copy of the global file's line does not count: get() reads the files for
it. A copy is a value load() recorded, so a long-running process sees an
edit, or a value equal to the line in the file now (put there by
systemd's EnvironmentFile= or by an older loader).

# @scry.entry
# id: code.reflect-env-loader~d11ee5d3
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:reflect-env", "reflect-env", "topic:config", "config", "scope:runtime", "runtime"]
# summary: >
#   The one parser and lookup for reflect.env files: process environment,
#   then the project's reflect.env, then agent/runtime/reflect.env. Strips
#   quotes and a leading `export`. load() exports the global file and
#   records which variables came from it, so they never outrank a file.
#   unknown_names() is what reflect doctor uses to report a setting no
#   code reads. Also: env loader, config precedence, REFLECT_ENV_FROM_FILE,
#   quoted value, export prefix, misspelled setting, box default.
# rationale: >
#   Four precedence orders and four parsers existed; one of them kept the
#   quotes, so a quoted value was ignored without any error (originator
#   question 1057).
# applies: >
#   adding a box setting, reading a setting from reflect.env, debugging a
#   setting with no effect, changing what overrides what
# seeded_questions:
#   - "Who wins, the environment or reflect.env?"
#   - "How do I read a setting from reflect.env?"
#   - "reflect.env precedence order"
#   - "doctor unknown name in reflect.env"
# @scry.entry.end
"""

from __future__ import annotations

import difflib
import hashlib
import os
import re
from pathlib import Path
from typing import Iterator, Optional

FILE_NAME = "reflect.env"

# "NAME:digest,..." for the variables load() copied out of a file. Child
# processes inherit it with the variables.
FROM_FILE_VAR = "REFLECT_ENV_FROM_FILE"

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_cache: dict[Path, tuple[tuple[int, int], dict[str, str]]] = {}


def global_file(root: Path) -> Path:
    return Path(root) / "agent" / "runtime" / FILE_NAME


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse(path: Path) -> dict[str, str]:
    """KEY=value lines of one file; {} when it cannot be read. Never raises."""
    path = Path(path)
    try:
        stat = path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        hit = _cache.get(path)
        if hit and hit[0] == stamp:
            return dict(hit[1])
        text = path.read_text()
    except (OSError, UnicodeError):
        return {}
    values: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name.startswith("export "):
            name = name[len("export "):].strip()
        if name:
            values[name] = _unquote(value)
    _cache[path] = (stamp, values)
    return dict(values)


def find_project_file(start: Path) -> Optional[Path]:
    """The nearest reflect.env at or above `start` (10 levels at most)."""
    directory = Path(start).resolve()
    for _ in range(10):
        candidate = directory / FILE_NAME
        if candidate.is_file():
            return candidate
        if directory.parent == directory:
            break
        directory = directory.parent
    return None


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", "replace")).hexdigest()[:12]


def _marks() -> dict[str, str]:
    pairs = (p.partition(":") for p in os.environ.get(FROM_FILE_VAR, "").split(","))
    return {name: digest for name, _, digest in pairs if name}


def _is_file_copy(name: str, value: str, global_path: Path) -> bool:
    if _marks().get(name) == _digest(value):
        return True
    return parse(global_path).get(name) == _unquote(value)


def candidates(
    name: str,
    project_dir: Optional[Path] = None,
    global_path: Optional[Path] = None,
) -> Iterator[str]:
    """Every non-empty value of `name`, strongest first.

    For a caller that skips values it cannot use. Without `global_path`
    there is no file to read again, so the environment's value counts
    wherever it came from.
    """
    value = os.environ.get(name, "")
    if value and (global_path is None or not _is_file_copy(name, value, Path(global_path))):
        value = _unquote(value)
        if value:
            yield value
    files = []
    if project_dir is not None:
        found = find_project_file(project_dir)
        if found is not None:
            files.append(found)
    if global_path is not None:
        files.append(Path(global_path))
    for path in files:
        value = parse(path).get(name, "")
        if value:
            yield value


def get(
    name: str,
    project_dir: Optional[Path] = None,
    global_path: Optional[Path] = None,
) -> Optional[str]:
    """The value of `name` in the one precedence order, or None."""
    return next(candidates(name, project_dir, global_path), None)


def load(global_path: Path) -> None:
    """Copy the global file into os.environ for readers of the environment.

    A variable that is already set is never overwritten. Never raises.
    """
    marks = _marks()
    added = False
    for name, value in parse(global_path).items():
        if name in os.environ:
            continue
        try:
            os.environ[name] = value
        except (ValueError, OSError):
            continue
        marks[name] = _digest(value)
        added = True
    if added:
        os.environ[FROM_FILE_VAR] = ",".join(f"{n}:{d}" for n, d in sorted(marks.items()))


# ── names nothing reads ──────────────────────────────────────────────────

# Read by the Claude CLI, its tools or the HTTP libraries, not by our code.
_FOREIGN_PREFIXES = (
    "ANTHROPIC_", "AWS_", "BASH_", "CLAUDE_", "DISABLE_", "MAX_", "MCP_", "OTEL_",
)
_FOREIGN_NAMES = frozenset((
    "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "IS_SANDBOX", "PATH", "TZ",
))
_CODE_DIRS = ("cli", "lib", "mcp", "runtime", "dashboard", "bin")
_SKIP_DIRS = frozenset((
    "tracks", "projects", "tests", "node_modules", "__pycache__", "state", "design",
))
_QUOTED = re.compile(r"""["']([A-Z][A-Z0-9_]{2,})["']""")
_SHELL = re.compile(r"\$\{?([A-Z][A-Z0-9_]{2,})")


def _names_in_code(package_dir: Path) -> set[str]:
    found: set[str] = set()
    for top in _CODE_DIRS:
        for directory, subdirs, files in os.walk(package_dir / top):
            subdirs[:] = [d for d in subdirs if d not in _SKIP_DIRS and not d.startswith(".")]
            for file_name in files:
                is_python = file_name.endswith(".py")
                if file_name.startswith("test_") or not (is_python or top == "bin"):
                    continue
                try:
                    text = Path(directory, file_name).read_text()
                except (OSError, UnicodeError):
                    continue
                found.update(_QUOTED.findall(text))
                if not is_python:
                    found.update(_SHELL.findall(text))
    return found


def _names_in_track_configs(root: Path) -> set[str]:
    """Variables a track config or providers.yaml names to hold a key."""
    paths = list((root / "agent" / "runtime" / "tracks").glob("*/config.yaml"))
    paths.append(root / "agent" / "runtime" / "providers.yaml")
    found: set[str] = set()
    for path in paths:
        try:
            text = path.read_text()
        except (OSError, UnicodeError):
            continue
        found.update(re.findall(r"""\w*_env:\s*["']?([A-Za-z_]\w*)""", text))
    return found


def _weblab_names() -> Optional[set[str]]:
    try:
        from agent.dashboard.weblab import FLAGS
        return {flag.env_var for flag in FLAGS}
    except Exception:  # noqa: BLE001
        return None


def unknown_names(root: Path, package_dir: Optional[Path] = None) -> list[str]:
    """One line per name in a reflect.env file that no code reads.

    Looks at agent/runtime/reflect.env, <root>/reflect.env and each linked
    project's reflect.env. A line holds the name and the file, never a value.
    """
    root = Path(root)
    paths = [global_file(root), root / FILE_NAME]
    paths += sorted((root / "agent" / "projects").glob(f"*/{FILE_NAME}"))
    entries = [(path, name) for path in paths for name in parse(path)]
    if not entries:
        return []
    known = _names_in_code(package_dir or Path(__file__).resolve().parents[1])
    known |= _names_in_track_configs(root) | _FOREIGN_NAMES
    weblabs = _weblab_names()
    lines = []
    for path, name in entries:
        if name.startswith("REFLECT_WL_"):
            if weblabs is None or name in weblabs:
                continue
        elif name in known or name.startswith(_FOREIGN_PREFIXES):
            continue
        # A line that is not a variable name may be a pasted key: not printed.
        if not _NAME.match(name):
            lines.append(f"a line whose name is not a variable name, in {path}")
            continue
        close = difflib.get_close_matches(name, sorted(known | (weblabs or set())), n=1, cutoff=0.85)
        hint = f" (did you mean {close[0]}?)" if close else ""
        lines.append(f"{name} in {path}{hint}")
    return lines
