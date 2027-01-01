# @scry.entry
# id: code.dashboard-folder-zip~a71a5cb4
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:zip", "zip",
#        "topic:file-explorer", "file-explorer", "topic:downloads", "downloads"]
# summary: >
#   What goes into the zip of a folder downloaded from the Files page, and
#   how it is written: the walk (symlinks not followed), the leave-out rules
#   (.git, node_modules, .venv and caches, key and credential file names,
#   text files that hold a stored secret value), the signature that lets an
#   unchanged folder reuse its zip, and the entry-by-entry write with a 10
#   GiB disk reserve and Cancel. No size or file-count limit. Also: folder
#   zip, LEFT-OUT.txt, leave out secrets, disk guard, stored, deflate.
# rationale: >
#   A button that takes a whole tree off the box needs stricter rules than
#   showing one file at a time.
# applies: >
#   changing what a folder zip leaves out, changing how the zip is written,
#   debugging a missing file in a downloaded folder
# seeded_questions:
#   - "What does a folder zip leave out?"
#   - "Does a folder zip include secrets or .env files?"
#   - "folder zip disk guard reserve"
# depends_on: ["design.folder-zip-download~958d20c9"]
# @scry.entry.end
"""The walk, the leave-out rules and the writer of a folder zip."""
from __future__ import annotations

import fnmatch
import hashlib
import os
import shutil
import stat
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from agent.dashboard.core import fs as core
from agent.lib import secret_redact

CHUNK = 1024 * 1024
#: Free space the box keeps, as drop uploads do. Not a limit on zips.
DEFAULT_RESERVE = 10 * 1024 ** 3
SKIP_DIRS = frozenset({
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".cache", ".turbo", ".next",
})
KEY_NAMES = (".env*", ".dev.vars*", "*.pem", "*.key", ".npmrc", ".pypirc", ".netrc")
#: Already compressed: stored as they are, and not searched for secrets.
STORED_EXTS = frozenset({
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".avif", ".mp4", ".m4v",
    ".mov", ".webm", ".mp3", ".m4a", ".ogg", ".zip", ".gz", ".tgz", ".bz2",
    ".xz", ".zst", ".7z", ".rar", ".whl", ".jar", ".docx", ".xlsx", ".pptx",
    ".ipa", ".apk", ".woff", ".woff2",
})
LEFT_OUT_NAME = "LEFT-OUT.txt"


class Cancelled(Exception):
    pass


class NoSpace(Exception):
    def __init__(self, need: int, free: int):
        super().__init__("not enough disk space")
        self.need, self.free = need, free


@dataclass
class Plan:
    """The files a zip will hold, and what was left out and why."""
    files: list[tuple[str, str, int, int]] = field(default_factory=list)  # (path, name, size, mtime_ns)
    left_out: list[tuple[str, str]] = field(default_factory=list)        # (name, reason)
    total: int = 0


def reserve_bytes() -> int:
    raw = os.environ.get("REFLECT_ZIP_RESERVE_BYTES", "")
    return int(raw) if raw.isdigit() else DEFAULT_RESERVE


def free_bytes(p: Path) -> int:
    return shutil.disk_usage(p).free


def key_name(name: str) -> bool:
    low = name.lower()
    return any(fnmatch.fnmatchcase(low, pat) for pat in KEY_NAMES)


def walk(top: Path, check: Callable[[], None] = lambda: None) -> Plan:
    """Every file under ``top`` that may leave the box. ``top`` is resolved
    first; no symlink inside it is followed, so nothing outside it is read.
    ``check`` is called per folder and may raise Cancelled."""
    plan = Plan()
    top = top.resolve()
    stack = [(str(top), "")]
    while stack:
        check()
        folder, prefix = stack.pop()
        try:
            with os.scandir(folder) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError:
            plan.left_out.append((prefix or ".", "cannot be read"))
            continue
        for e in entries:
            rel = prefix + e.name
            try:
                rel.encode("utf-8")
            except UnicodeEncodeError:
                plan.left_out.append((rel.encode("utf-8", "replace").decode(), "name is not valid UTF-8"))
                continue
            try:
                if e.is_symlink():
                    plan.left_out.append((rel, "link, not followed"))
                    continue
                st = e.stat(follow_symlinks=False)
            except OSError:
                plan.left_out.append((rel, "cannot be read"))
                continue
            is_dir = stat.S_ISDIR(st.st_mode)
            if core.secret_path(e.path, e.name):
                plan.left_out.append((rel + ("/" if is_dir else ""), "secrets"))
            elif is_dir:
                if e.name in SKIP_DIRS:
                    plan.left_out.append((rel + "/", "not source files"))
                else:
                    stack.append((e.path, rel + "/"))
            elif not stat.S_ISREG(st.st_mode):
                plan.left_out.append((rel, "not a regular file"))
            elif key_name(e.name):
                plan.left_out.append((rel, "key or password file"))
            else:
                plan.files.append((e.path, rel, st.st_size, st.st_mtime_ns))
                plan.total += st.st_size
    plan.files.sort(key=lambda f: f[1])
    plan.left_out.sort()
    return plan


def signature(plan: Plan) -> str:
    """Changes when a file, or the stored secrets that are searched for, change."""
    h = hashlib.sha256()
    for _path, name, size, mtime in plan.files:
        h.update(f"{name}\0{size}\0{mtime}\n".encode())
    for name, why in plan.left_out:
        h.update(f"-{name}\0{why}\n".encode())
    for value, _name in secret_redact.known()[0]:
        h.update(hashlib.sha256(value.encode()).digest())
    return h.hexdigest()


def holds_secret(path: str, size: int, check: Callable[[], None] = lambda: None) -> bool:
    """True if a text file holds a stored secret value (its first ``size`` bytes)."""
    values = [v.encode() for v, _ in secret_redact.known()[0]]
    if not values or Path(path).suffix.lower() in STORED_EXTS:
        return False
    overlap = max(len(v) for v in values) + 1
    tail = b""
    left = size
    with open(path, "rb") as fh:
        first = True
        while left > 0:
            check()
            chunk = fh.read(min(CHUNK, left))
            if not chunk:
                break
            left -= len(chunk)
            if first and b"\0" in chunk[:8192]:
                return False
            first = False
            data = tail + chunk
            # A fast substring pass first; the redactor's own rule decides.
            if any(v in data for v in values) and secret_redact.find(data.decode("utf-8", "replace")):
                return True
            tail = data[-overlap:]
    return False


def _left_out_text(left_out: list[tuple[str, str]]) -> str:
    return "Left out of this zip:\n\n" + "".join(f"{name}  ({why})\n" for name, why in left_out)


def write(plan: Plan, root_name: str, out: Path, *,
          check: Callable[[], None] = lambda: None,
          progress: Callable[[int], None] = lambda done: None) -> list[tuple[str, str]]:
    """Write the zip entry by entry, in constant memory, under ``root_name/``.

    Returns everything left out (the walk's list plus files that hold a
    secret or could not be read). Raises NoSpace before writing when the
    input does not fit above the reserve, and during it if the reserve is
    reached; the caller removes the partial file.
    """
    keep = reserve_bytes()
    need = plan.total + 200 * len(plan.files)
    free = free_bytes(out.parent)
    if free - need < keep:
        raise NoSpace(need, max(0, free - keep))
    left_out = list(plan.left_out)
    done = since = 0
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w+b") as raw, zipfile.ZipFile(raw, "w", allowZip64=True) as zf:
        for path, name, size, _mtime in plan.files:
            check()
            try:
                if holds_secret(path, size, check):
                    left_out.append((name, "holds a stored secret"))
                    done += size
                    continue
                src = open(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb")
                info = zipfile.ZipInfo.from_file(path, f"{root_name}/{name}", strict_timestamps=False)
            except OSError:
                left_out.append((name, "cannot be read"))
                done += size
                continue
            stored = Path(name).suffix.lower() in STORED_EXTS
            info.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            # The attribute is public from Python 3.13, private before it.
            info._compresslevel = None if stored else 1  # type: ignore[attr-defined]
            info.file_size = size
            with src, zf.open(info, "w", force_zip64=size >= 2 ** 31) as dst:
                left = size  # a file that grows meanwhile is cut at the walked size
                while left > 0:
                    check()
                    chunk = src.read(min(CHUNK, left))
                    if not chunk:
                        break
                    dst.write(chunk)
                    left -= len(chunk)
                    done += len(chunk)
                    since += len(chunk)
                    if since >= 64 * CHUNK:
                        since = 0
                        free = free_bytes(out.parent)
                        if free < keep:
                            raise NoSpace(plan.total - done, 0)
                    progress(done)
            progress(done)
        if left_out:
            listed = {name for _p, name, _s, _m in plan.files}
            entry = LEFT_OUT_NAME if LEFT_OUT_NAME not in listed else "LEFT-OUT (zip).txt"
            zf.writestr(f"{root_name}/{entry}", _left_out_text(sorted(left_out)))
    return sorted(left_out)
