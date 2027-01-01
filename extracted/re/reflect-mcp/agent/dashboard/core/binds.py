# @scry.entry
# id: code.dashboard-file-binds~6d1f4a83
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:scry-binds", "scry-binds", "topic:dashboard", "dashboard",
#        "topic:file-explorer", "file-explorer"]
# summary: >
#   The scry binds of one file for the file page (question 1033, answer
#   iv): the file's own bind markers (out) and the binds in other files
#   that point at this file or at an anchor in it (in), each with the line
#   in this file and the file and line of the other end. Read from file
#   text, found with git grep and cached for 60 s, because scry__bind has
#   no line number and keeps one row per local id. Also: file_binds, bound
#   by, bind line, loose fragment to line, markdown data-line attributes,
#   GET /api/v1/fs/binds.
# rationale: >
#   The scry index cannot say where a bind is or list every bind to a
#   file, so the page needs the marker lines themselves.
# applies: >
#   changing which binds the file page shows, changing how a bind target
#   resolves to a line, adding line numbers to rendered Markdown
# seeded_questions:
#   - "How does the file page find the binds that point at a file?"
#   - "fs binds endpoint git grep cache"
# @scry.entry.end
"""Scry binds of one file, read from file text (see the marker)."""
from __future__ import annotations

import re
import sqlite3
import subprocess
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Callable

# A marker line starts with a comment opener; a marker token quoted in
# prose or inline code does not, and is not a bind.
_OPEN = r"^[ \t]*(?:#+|//+|<!--|/\*+|\*|\{/\*|--)[ \t]*"
BIND_RE = re.compile(_OPEN + r"@scry\.bind[ \t]+([A-Za-z0-9._-]+(?:~[A-Za-z0-9]+)?)[ \t]+"
                     r"([A-Za-z0-9._-]+~[A-Za-z0-9]+\S*)(.*)$")
ANCHOR_RE = re.compile(_OPEN + r"@scry\.anchor[ \t]+([A-Za-z0-9._-]+~[A-Za-z0-9]+)")
_FENCE_RE = re.compile(r"^ {0,3}(```|~~~)")
_CLOSER_RE = re.compile(r"[ \t]*(?:-->|\*/\}?)[ \t]*$")

GREP_PATTERN = r"@scry\.(bind|anchor)[[:space:]]"
# Copies of marked files made by benchmark runs would list every bind twice.
GREP_EXCLUDE = (":(exclude)agent/runtime/benchmark-runs",)
TTL_SECONDS = 60.0
MAX_FILE_BYTES = 1024 * 1024


def _plain_lines(text: str, markdown: bool):
    """(n, line) for every line; a Markdown file's fenced blocks are skipped."""
    fence = ""
    for n, line in enumerate(text.split("\n"), 1):
        if markdown:
            m = _FENCE_RE.match(line)
            if m and not fence:
                fence = m.group(1)
                continue
            if fence:
                if m and m.group(1) == fence:
                    fence = ""
                continue
        yield n, line


def split_refs(token: str) -> list[tuple[str, str]]:
    """``spec.x~1#FR1,FR3`` -> [(spec.x~1, FR1), (spec.x~1, FR3)]."""
    out: list[tuple[str, str]] = []
    target = ""
    for piece in token.split(","):
        if not piece:
            continue
        if "~" in piece:
            target, _, frag = piece.partition("#")
        else:
            frag = piece.lstrip("#")
        if target:
            out.append((target, frag))
    return out


def parse(text: str, markdown: bool) -> tuple[list[dict], dict[str, int]]:
    """A file's binds (one per target and fragment) and its anchors' lines."""
    binds: list[dict] = []
    anchors: dict[str, int] = {}
    if "@scry." not in text:
        return binds, anchors
    for n, line in _plain_lines(text, markdown):
        a = ANCHOR_RE.match(line)
        if a:
            anchors[a.group(1)] = n
            continue
        m = BIND_RE.match(line)
        if not m:
            continue
        comment = _CLOSER_RE.sub("", m.group(3)).strip()
        for target, frag in split_refs(_CLOSER_RE.sub("", m.group(2))):
            binds.append({"line": n, "local": m.group(1), "target": target,
                          "fragment": frag, "comment": comment})
    return binds, anchors


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def locate(text: str, fragment: str, markdown: bool) -> int | None:
    """The line a loose fragment names: a heading, a list item, a table
    row's first cell or a bold lead; None when nothing does."""
    if not fragment:
        return None
    end = r"(?![\w]|\.\w|-\w)"
    name = re.escape(fragment)
    strong = re.compile(rf"^\s*(?:#+\s+|(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?|\|\s*|(?=\*\*))\**`?{name}{end}")
    weak = re.compile(rf"^\s*(?:#+\s*|//\s*)?{name}[.:]")
    lines = list(_plain_lines(text, markdown))
    for pat in (strong, weak):
        for n, line in lines:
            if pat.match(line):
                return n
    want = _slug(fragment)
    for n, line in lines:
        m = re.match(r"^#{1,6}\s+(.*)$", line)
        if m and want and _slug(m.group(1)) == want:
            return n
    return None


# ── the repository's index of binds and anchors ──────────────────────────

_lock = threading.Lock()
_index: dict[str, tuple[float, dict[str, tuple[list[dict], dict[str, int]]]]] = {}
_parsed: dict[str, tuple[tuple[int, int], tuple[list[dict], dict[str, int]]]] = {}


def _read(p: Path) -> str:
    try:
        with p.open("rb") as f:
            return f.read(MAX_FILE_BYTES).decode("utf-8", "replace")
    except OSError:
        return ""


def _grep(root: Path) -> list[str]:
    # A project that is not a git repository is searched file by file.
    for mode in (["--untracked"], ["--no-index"]):
        try:
            got = subprocess.run(
                ["git", "-C", str(root), "grep", *mode, "-I", "-l", "-z", "-E", GREP_PATTERN,
                 "--", ".", *GREP_EXCLUDE],
                capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return []
        if got.returncode != 128:
            return [p for p in got.stdout.decode("utf-8", "replace").split("\0") if p]
    return []


def repo_index(root: Path) -> dict[str, tuple[list[dict], dict[str, int]]]:
    """{path: (binds, anchors)} of the repository, at most TTL_SECONDS old."""
    key = str(root)
    with _lock:
        got = _index.get(key)
        if got and time.monotonic() - got[0] < TTL_SECONDS:
            return got[1]
        out: dict[str, tuple[list[dict], dict[str, int]]] = {}
        for rel in _grep(root):
            p = root / rel
            try:
                st = p.stat()
            except OSError:
                continue
            stamp = (st.st_mtime_ns, st.st_size)
            hit = _parsed.get(str(p))
            if not hit or hit[0] != stamp:
                hit = (stamp, parse(_read(p), rel.endswith(".md")))
                _parsed[str(p)] = hit
            if hit[1][0] or hit[1][1]:
                out[rel] = hit[1]
        _index[key] = (time.monotonic(), out)
        return out


def clear_cache() -> None:
    with _lock:
        _index.clear()
        _parsed.clear()


# ── one file's binds ─────────────────────────────────────────────────────

def _docs(db: Path, column: str, values: list[str]) -> list[tuple[str, str]]:
    if not db.exists() or not values:
        return []
    try:
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0) as con:
            marks = ",".join("?" * len(values))
            return con.execute(f"SELECT id, current_path FROM scry__doc WHERE {column} IN ({marks})",
                               values).fetchall()
    except sqlite3.Error:
        return []


def title_of(text: str, path: str) -> str:
    """A Markdown file's first heading, else the file's name."""
    if path.endswith(".md"):
        for _, line in _plain_lines(text, True):
            if line.startswith("# ") and "@scry." not in line:
                return line[2:].strip()
    return path.rsplit("/", 1)[-1]


def file_binds(root: Path, db: Path, rel: str, text: str, marker_id: str,
               allowed: Callable[[str], bool]) -> list[dict]:
    """Every bind of the file at ``rel``, outgoing then incoming.

    ``line`` is in this file and ``other_line`` in ``other_path``; either is
    1 when the bind names a whole file or a fragment nothing matches.
    ``other_path`` is "" for a broken bind (no document or anchor has the
    target id) and for a target the explorer refuses to show.
    """
    markdown = rel.endswith(".md")
    mine, anchors = parse(text, markdown)
    index = repo_index(root)
    anchor_at = {a: (path, n) for path, (_, found) in index.items() for a, n in found.items()}
    anchor_at.update({a: (rel, n) for a, n in anchors.items()})
    wanted = [b["target"] for b in mine if b["target"] not in anchor_at]
    paths = {i: p for i, p in _docs(db, "id", sorted(set(wanted))) if p}
    cache: dict[str, str] = {rel: text}

    def body(path: str) -> str:
        if path not in cache:
            cache[path] = _read(root / path) if allowed(path) else ""
        return cache[path]

    out: list[dict] = []
    for b in mine:
        target, frag = b["target"], b["fragment"]
        other, other_line = "", 1
        if target in anchor_at:
            other, other_line = anchor_at[target]
        elif target in paths:
            other = paths[target]
        known = bool(other)
        if other and (not allowed(other) or not (root / other).is_file()):
            other = ""
        if other and frag:
            other_line = locate(body(other), frag, other.endswith(".md")) or other_line
        out.append({**b, "dir": "out", "other_path": other, "other_line": other_line,
                    "broken": not known, "title": title_of(body(other), other) if other else target})

    ids = {marker_id} if marker_id else set()
    if not ids:
        ids = {i for i, _ in _docs(db, "current_path", [rel])}
    targets = ids | set(anchors)
    for path, (binds, _) in sorted(index.items()):
        if path == rel or not allowed(path):
            continue
        for b in binds:
            if b["target"] not in targets:
                continue
            if b["target"] in anchors:
                line = anchors[b["target"]]
            else:
                line = locate(text, b["fragment"], markdown) or 1
            out.append({**b, "dir": "in", "line": line, "other_path": path,
                        "other_line": b["line"], "broken": False,
                        "title": title_of(body(path), path)})
    return out


# ── source lines in rendered Markdown ────────────────────────────────────

#: The source line of the first line being rendered, while a caller wants
#: each block of the HTML to carry data-line.
_FIRST_LINE: ContextVar[int | None] = ContextVar("md_first_line", default=None)


@contextmanager
def source_lines(first_line: int):
    token = _FIRST_LINE.set(first_line)
    try:
        yield
    finally:
        _FIRST_LINE.reset(token)


def source_line_rule(state) -> None:
    """markdown-it core rule: data-line on every block, inside source_lines()."""
    first = _FIRST_LINE.get()
    if first is None:
        return
    for token in state.tokens:
        if token.map and token.block and token.nesting >= 0 and token.type != "inline":
            token.attrSet("data-line", str(first + token.map[0]))
