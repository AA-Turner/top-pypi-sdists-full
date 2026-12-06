# Copyright (C) 2026 Comfy Org. This file is part of comfy-cli-slim, a modified
# version of comfy-cli, and is licensed under the GNU General Public License
# version 3 only, the same as comfy-cli (see LICENSE).
#
# `comfy node validate` warns about exec, eval and semicolon-joined statements
# by running `python -m ruff check . --select S102,S307,E702 --exit-zero`, and
# `comfy node check-compatibility` runs the same rules with JSON output and no
# default excludes, failing when a file could not be checked. This module
# answers both without ruff, so comfy-cli-slim does not need the ruff wheel. It reports everything ruff reports, and sometimes more:
# test_cli_slim.py checks that against ruff on the fixtures in testdata/scan.
# noqa comments are not honoured: a pack cannot silence its own exec/eval warning.
#
# Not read, unlike ruff: a pack's own ruff configuration, .gitignore, and
# notebooks (.ipynb), which ComfyUI never imports. Only .py and .pyi files are
# scanned.
"""Scan a tree for S102 (exec), S307 (eval) and E702 (semicolons)."""

from __future__ import annotations

import ast
import io
import json
import os
import subprocess
import tokenize
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

RULES = {
    "S102": "Use of `exec` detected",
    "S307": "Use of possibly insecure function; consider using `ast.literal_eval`",
    "E702": "Multiple statements on one line (semicolon)",
}

RUFF_0_15_DEFAULT_EXCLUDES = frozenset(
    {
        ".bzr",
        ".direnv",
        ".eggs",
        ".git",
        ".git-rewrite",
        ".hg",
        ".ipynb_checkpoints",
        ".mypy_cache",
        ".nox",
        ".pants.d",
        ".pyenv",
        ".pytest_cache",
        ".pytype",
        ".ruff_cache",
        ".svn",
        ".tox",
        ".venv",
        ".vscode",
        "__pypackages__",
        "_build",
        "buck-out",
        "dist",
        "node_modules",
        "site-packages",
        "venv",
    }
)

_BUILTIN_CALLS = {"exec": "S102", "eval": "S307"}
INVALID_SYNTAX = "invalid-syntax"


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    col: int
    code: str
    message: str = ""

    def render(self) -> str:
        if self.code == INVALID_SYNTAX:
            return f"{self.path}:{self.line}:{self.col}: {INVALID_SYNTAX}: {self.message}"
        return f"{self.path}:{self.line}:{self.col}: {self.code} {RULES[self.code]}"


def iter_sources(root: Path, exclude: Iterable[str] = RUFF_0_15_DEFAULT_EXCLUDES) -> Iterator[Path]:
    skip = frozenset(exclude)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        for name in sorted(filenames):
            if name.endswith((".py", ".pyi")):
                yield Path(dirpath) / name


def _builtin_aliases(tree: ast.Module) -> tuple[dict[str, str], set[str]]:
    aliases: dict[str, str] = {}
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "builtins":
            for alias in node.names:
                if alias.name in _BUILTIN_CALLS:
                    aliases[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "builtins":
                    modules.add(alias.asname or "builtins")
    return aliases, modules


def _call_codes(func: ast.expr, aliases: dict[str, str], modules: set[str]) -> list[str]:
    codes = []
    if isinstance(func, ast.Name):
        if func.id in _BUILTIN_CALLS:
            codes.append(_BUILTIN_CALLS[func.id])
        if func.id in aliases:
            codes.append(_BUILTIN_CALLS[aliases[func.id]])
    elif (
        isinstance(func, ast.Attribute)
        and func.attr in _BUILTIN_CALLS
        and isinstance(func.value, ast.Name)
        and func.value.id in modules
    ):
        codes.append(_BUILTIN_CALLS[func.attr])
    return sorted(set(codes))


def _byte_col_to_char_col(line: str, byte_col: int) -> int:
    return len(line.encode("utf-8", errors="surrogatepass")[:byte_col].decode("utf-8", errors="ignore"))


def _string_calls(const: ast.Constant, source: str, lines: list[str], aliases, modules) -> list[tuple[int, int, str]]:
    """Exec/eval calls inside any string, not only annotations, so no annotation form ruff checks is missed."""
    if not any(name in const.value for name in (*_BUILTIN_CALLS, *aliases)):
        return []
    try:
        inner = ast.parse("(" + const.value + ")", mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    inner_lines = ("(" + const.value + ")").split("\n")
    found = [
        (n, code) for n in ast.walk(inner) if isinstance(n, ast.Call) for code in _call_codes(n.func, aliases, modules)
    ]
    if not found:
        return []
    line = lines[const.lineno - 1]
    start = _byte_col_to_char_col(line, const.col_offset)
    segment = ast.get_source_segment(source, const) or ""
    prefix = len(segment) - len(segment.lstrip("rRbBuUfF"))
    quote = 3 if segment[prefix : prefix + 3] in ('"""', "'''") else 1
    exact = len(segment) >= prefix + 2 * quote and segment[prefix + quote : len(segment) - quote] == const.value
    hits = []
    for n, code in found:
        if not exact:
            hits.append((const.lineno, start + 1, code))
            continue
        col = _byte_col_to_char_col(inner_lines[n.lineno - 1], n.col_offset)
        if n.lineno == 1:
            col -= len("(")
            hits.append((const.lineno, start + prefix + quote + col + 1, code))
        else:
            hits.append((const.lineno + n.lineno - 1, col + 1, code))
    return hits


def _calls(tree: ast.Module, source: str) -> list[tuple[int, int, str]]:
    """Calls spelled exec/eval, scopes deliberately unresolved: no rebinding can hide a builtin call ruff reports."""
    aliases, modules = _builtin_aliases(tree)
    lines = source.split("\n")  # ast counts only \n as a line break
    hits: list[tuple[int, int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            col = _byte_col_to_char_col(lines[node.lineno - 1], node.col_offset) + 1
            hits += [(node.lineno, col, c) for c in _call_codes(node.func, aliases, modules)]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            hits += _string_calls(node, source, lines, aliases, modules)
    return hits


def _semicolons(tokens: list[tokenize.TokenInfo]) -> list[tuple[int, int]]:
    hits: list[tuple[int, int]] = []
    trailing = {tokenize.NEWLINE, tokenize.NL, tokenize.COMMENT, tokenize.ENDMARKER}
    run: list[tokenize.TokenInfo] = []
    for tok in tokens:
        if tok.type == tokenize.OP and tok.string == ";":
            run.append(tok)
            continue
        if tok.type not in trailing:
            hits += [(s.start[0], s.start[1] + 1) for s in run]
        run = []
    return hits


def scan_file(path: Path, display: str, select: Iterable[str]) -> list[Finding]:
    wanted = set(select)
    try:
        with tokenize.open(path) as fh:
            source = fh.read()
        tree = ast.parse(source, filename=display)
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except SyntaxError as err:
        return [Finding(display, err.lineno or 1, err.offset or 1, INVALID_SYNTAX, err.msg)]
    except (UnicodeDecodeError, ValueError, OSError) as err:
        return [Finding(display, 1, 1, INVALID_SYNTAX, str(err))]
    except (RecursionError, MemoryError):
        return [Finding(display, 1, 1, INVALID_SYNTAX, "too deeply nested to check")]
    hits = [h for h in _calls(tree, source) if h[2] in wanted]
    if "E702" in wanted:
        hits += [(line, col, "E702") for line, col in _semicolons(tokens)]
    return sorted(Finding(display, ln, col, code) for ln, col, code in hits)


def scan_tree(
    root: str | os.PathLike[str],
    select: Iterable[str] = ("S102", "S307", "E702"),
    exclude: Iterable[str] = RUFF_0_15_DEFAULT_EXCLUDES,
) -> list[Finding]:
    base = Path(root)
    select = tuple(select)
    out: list[Finding] = []
    for path in iter_sources(base, exclude):
        out += scan_file(path, path.relative_to(base).as_posix(), select)
    return sorted(out)


def _json_diagnostic(base: Path, f: Finding) -> dict:
    """Ruff's JSON shape for the fields comfy-cli reads; a file not checked is coded invalid-syntax, as in ruff."""
    syntax = f.code == INVALID_SYNTAX
    return {
        "code": f.code,
        "filename": str(base / f.path),
        "location": {"row": f.line, "column": f.col},
        "message": f.message if syntax else RULES[f.code],
    }


def run(
    root: str = ".",
    select: Iterable[str] = ("S102", "S307", "E702"),
    exclude: Iterable[str] = RUFF_0_15_DEFAULT_EXCLUDES,
    output_format: str = "concise",
) -> subprocess.CompletedProcess[str]:
    findings = scan_tree(root, select, exclude)
    if output_format == "json":
        base = Path(root)
        stdout = json.dumps([_json_diagnostic(base, f) for f in findings])
    else:
        stdout = "".join(f.render() + "\n" for f in findings)
    return subprocess.CompletedProcess(args=["comfy-cli-slim-scan", root], returncode=0, stdout=stdout, stderr="")
