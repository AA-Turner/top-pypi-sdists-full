"""What every code capture shares: paths as they are recorded, and the names, folders and `.probeignore` patterns that
are never captured. How a run's code is recorded: `diff/`."""

from __future__ import annotations

import fnmatch
import hashlib
import os
import unicodedata
import re
from typing import Any
from probe.foundation.key_files import get_key_file_kind
from probe.foundation.walk_skips import (  # noqa: F401 -- CACHEDIR_* served here as before
    CACHEDIR_SIGNATURE,
    CACHEDIR_TAG,
    GENERATED_DIRS,
    is_tagged_cache_dir,
)
from ...recording_rules import recording_rules as _ignore
from ...errors import RosError


class SnapshotError(RosError):
    """Git plumbing failed or the cwd is not a git repository."""


def _utf8_clean(path: str) -> bool:
    try:
        path.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _printable(path: str) -> str:
    """A surrogate-escaped (non-UTF-8) name rendered with U+FFFD so it can be
    logged and stored in JSON; used only where the name is REPORTED, never
    where it must open the file."""
    return path if _utf8_clean(path) else path.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def make_printable(value: Any) -> Any:
    """``value`` with every text in it as `_printable` renders it: a file system or git may give names that are not
    UTF-8, and neither JSON nor Postgres takes them."""
    if isinstance(value, str):
        return _printable(value)
    if isinstance(value, dict):
        return {make_printable(key): make_printable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [make_printable(item) for item in value]
    return value


def wire_name(path: str) -> str:
    """The name a manifest path travels under to the server: NFC, which the
    server canonicalises to and echoes. The manifest keeps the path as the
    filesystem spelled it (already POSIX, see ``_posix``); restore and
    `probe code show` map back through this same function."""
    return unicodedata.normalize("NFC", path)


def _posix(rel: str) -> str:
    """Manifest paths are POSIX on every box: a Windows walk yields backslashes,
    which the server refuses and a Linux restore would not match. Recorded at
    capture time so the reader never has to know which box captured."""
    return rel.replace(os.sep, "/") if os.sep != "/" else rel


def is_inside_tree(path: str) -> bool:
    """True iff a manifest/archive path is relative and never leaves the tree.
    Git will not track a ``..`` component, so a manifest that carries one was
    not produced by the walk this module does -- treat it as hostile."""
    if not path or os.path.isabs(path) or "\0" in path:
        return False
    # Windows treats a backslash as a separator and `C:` as a drive: a name a
    # POSIX capture stored verbatim must not become `..\..\x` or `C:\x` on a
    # Windows restore. Split on BOTH separators; a plain `back\slash.py` still
    # passes (no dot segments), so real filenames are not lost.
    if path.startswith("\\") or re.match(r"^[A-Za-z]:", path):
        return False
    return all(seg not in ("", ".", "..") for seg in re.split(r"[\\/]", path))


def _entry_identity(e: dict[str, Any]) -> str:
    """One manifest entry's line in ``tree_sha256``. A withheld entry with no
    sha256 contributes its size instead, so two trees differing only in a
    withheld file of a different size still differ."""
    sha = e.get("sha256")
    if sha is None and e.get("source") == "withheld":
        sha = f"withheld:{e.get('size')}"
    return f"{e['path']}\0{e['mode']}\0{sha}\n"


def tree_digest(entries: list[dict[str, Any]]) -> str:
    """``tree_sha256`` over ``(path, mode, sha256)`` in path order."""
    digest = hashlib.sha256()
    for e in sorted(entries, key=lambda e: e["path"]):
        digest.update(_entry_identity(e).encode())
    return digest.hexdigest()


#: How many ``probeignore`` records one manifest lists (the first, by path);
#: ``n_probeignore`` counts them all. `*.jsonl` over a results tree matched
#: 6,667 files, 450 KB of one artifact row's meta.
PROBEIGNORE_REPORT_LIMIT = 50


class _Ignored:
    """Paths a ``.probeignore`` pattern excluded (plan (n)), reported under
    reason ``probeignore``: an excluded directory once (the top-most one), not
    once per file under it, and at most ``PROBEIGNORE_REPORT_LIMIT`` records,
    with the exact count in ``count``.

    Applied AFTER the safety stops: a credential is reported as one whatever
    the patterns say, and nothing here can re-include a path.
    """

    def __init__(self, rules: _ignore.IgnoreRules | None, cwd: str) -> None:
        self.rules = rules
        self.cwd = cwd
        self.records: dict[str, dict[str, Any]] = {}
        self._dirs: dict[str, bool] = {}
        self.count = 0

    def _dir(self, rel_dir: str) -> bool:
        hit = self._dirs.get(rel_dir)
        if hit is None:
            hit = self._dirs[rel_dir] = bool(
                self.rules
                and self.rules.ignored(rel_dir, base=self.cwd, is_dir=True, capture_root=self.cwd)
            )
        return hit

    def directory(self, rel_dir: str) -> bool:
        """For a walk that prunes: is this directory excluded (recorded if a
        `.probeignore` excluded it)?"""
        if self.rules is None or not self._dir(rel_dir):
            return False
        self.records.setdefault(rel_dir, {"path": rel_dir, "reason": _ignore.REASON})
        return True

    def _find_excluded(self, rel: str) -> str | None:
        """The excluded parent directory or the file itself, or None when nothing excludes it."""
        if self.rules is None:
            return None
        parts = rel.split("/")
        for depth in range(1, len(parts)):
            parent = "/".join(parts[:depth])
            if self._dir(parent):
                return parent
        if self.rules.ignored(rel, base=self.cwd, capture_root=self.cwd):
            return rel
        return None

    def is_ignored(self, rel: str) -> bool:
        """Is this file excluded? Records nothing: for a file reported under another reason."""
        return self._find_excluded(rel) is not None

    def path(self, rel: str) -> bool:
        """Is this file excluded, by itself or by an excluded parent directory?"""
        hit = self._find_excluded(rel)
        if hit is None:
            return False
        self.records.setdefault(hit, {"path": hit, "reason": _ignore.REASON})
        return True

    def report(self, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """The first ``PROBEIGNORE_REPORT_LIMIT`` records, minus any file an
        explicit ``include=`` captured anyway; ``count`` is set to all of them."""
        captured = {e["path"] for e in entries}
        records = [r for path, r in sorted(self.records.items()) if path not in captured]
        self.count = len(records)
        return records[:PROBEIGNORE_REPORT_LIMIT]


#: Root-level dependency descriptors captured as FILES, not just as the
#: enumerated interpreter packages — the lockfile is what a rebuild consumes,
#: and a dirty/gitignored one was previously lost with no record.
LOCKFILE_NAMES = (
    "uv.lock", "poetry.lock", "pyproject.toml", "environment.yml",
    "package-lock.json", "Cargo.lock",
)


def _is_lockfile(name: str) -> bool:
    return name in LOCKFILE_NAMES or fnmatch.fnmatch(name, "requirements*.txt")


# Directories that are rebuilt from a lockfile or a cache, never authored. Left
# in, the first snapshot of an ordinary Python project uploads a few hundred MB
# of `.venv` and calls it the experiment's code.
SKIP_GENERATED_DIRS = GENERATED_DIRS | {".hg", ".svn", "env", "virtualenv", ".eggs", "site-packages"}
#: Credential directories. An agent told to "keep the keys somewhere safe" makes
#: one of these; a snapshot must not then ship it. Applied to EVERY path
#: component, on every path: the git listing, the directory walk and `include=`
#: matches (the git path used to skip them only in the non-git walk, so an
#: untracked `.secrets/wandb` inside a repo went up).
SKIP_SECRET_DIRS = frozenset({".secrets", "secrets", ".aws", ".gnupg", ".ssh", ".docker", ".kube"})


#: Every folder a walk prunes (the output sweep and the read capture use it too).
SKIP_DIRS = SKIP_GENERATED_DIRS | SKIP_SECRET_DIRS


class TaggedCaches:
    """The top-most tagged cache folder above a relative path, each folder
    checked once. For listings that name files rather than walk folders (git's
    untracked list), where the walk's prune-on-entry is not available."""

    def __init__(self, root: str) -> None:
        self._root = root
        self._seen: dict[str, bool] = {}

    def top(self, rel: str) -> str | None:
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            folder = "/".join(parts[:i])
            hit = self._seen.get(folder)
            if hit is None:
                hit = self._seen[folder] = is_tagged_cache_dir(os.path.join(self._root, folder))
            if hit:
                return folder
        return None


SKIP_FILE_SUFFIXES = (".pyc", ".pyo", ".so", ".o", ".DS_Store")


def _skip_reason(name: str) -> str | None:
    """Why a file NAME keeps an untracked or walked file out of a capture
    (any kind of key file, or generated), or None. Also the rule `inputs` and
    `outputs` apply. Reported, so a caller who needs the file knows it is absent."""
    if get_key_file_kind(name) is not None:
        return "secret"
    if name.lower().endswith(SKIP_FILE_SUFFIXES) or name == ".DS_Store":
        return "generated"
    return None


def _tracked_skip_reason(name: str) -> str | None:
    """The name rule for a file git TRACKS: only a key file no project commits on
    purpose. A committed file is the project's own, and the key-word rule would
    drop code (`tap_core/secrets.py`, `sync-secrets.sh`) and the generated rule
    a committed native library -- both break a restore. Its content is scanned
    like any file's, and every tracked skip is announced."""
    return "secret" if get_key_file_kind(name, is_tracked=True) is not None else None


def _in_secret_dir(rel: str) -> bool:
    """Whether any directory component of a manifest path is a credential folder."""
    return any(part in SKIP_SECRET_DIRS for part in rel.split("/")[:-1])


