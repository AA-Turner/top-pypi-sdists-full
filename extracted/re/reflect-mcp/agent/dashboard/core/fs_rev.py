# <!-- @scry.entry
# id: code.fs-rev-git-read~b1710532
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:file-explorer"
#   - "file-explorer"
#   - "topic:git"
#   - "git"
#   - "topic:plan-dispatch"
#   - "plan-dispatch"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Reads one file as it was in a git commit, for /fs/<path>?rev=<commit>
#   (plan-format-and-dispatch design 8.3, unit P18). rev must be 7 to 40
#   hexadecimal characters; the repository is the one that holds the
#   file's own directory (a linked project reads its own history); every
#   git call takes its arguments as a list and no shell. Returns the text,
#   the short commit, its committer date and whether the file is unchanged
#   since. Also: fs rev, file at commit, git show commit path, pinned
#   design link, as-of-commit file view, rev validation, read-only git.
# rationale: >
#   The Plan position block of a directive links the design at the commit
#   the unit was sent from; without a route that returns a file at a
#   commit, such a link would show the current text and claim it was the
#   old one.
# applies: >
#   changing /fs?rev, writing a pinned link to a file, reading a file from
#   git history in the dashboard
# seeded_questions:
#   - "How does the dashboard open a file as of a commit?"
#   - "What does a bad rev on /fs return?"
#   - "fs rev commit banner"
# implements: ["design.plan-format-and-dispatch~ca6b5fd3#8.3"]
# @scry.entry.end -->
"""A file as it was in a git commit (design 8.3): read-only, no shell."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from agent.dashboard.core.fs import MAX_BYTES

REV_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
GIT_TIMEOUT = 10


class RevError(Exception):
    """A rev request that cannot be answered. `status` is 400 or 404."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass
class FileAtRev:
    commit: str            # full 40-character id
    short: str             # first 7 characters
    date: str              # committer date, ISO 8601
    current: bool          # the file now holds the same bytes
    data: bytes            # the file's bytes at the commit (not cut)


def valid_rev(rev: str) -> bool:
    return bool(REV_RE.match(rev or ""))


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    # A list and no shell: nothing in `args` is read by one.
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True,
                          timeout=GIT_TIMEOUT, check=False)


def _text(cp: subprocess.CompletedProcess) -> str:
    return cp.stdout.decode("utf-8", "replace").strip()


def read_at(p: Path, rev: str) -> FileAtRev:
    """The file `p` as of commit `rev`.

    Raises RevError(400) for a malformed rev or a directory, and
    RevError(404) for a commit the repository lacks, a path that is not
    in that commit, or a file with no repository.
    """
    if not valid_rev(rev):
        raise RevError(400, "rev must be 7 to 40 hexadecimal characters.")
    if p.is_dir():
        raise RevError(400, "rev opens a file, not a folder.")
    real = p.resolve()
    try:
        top = _text(_git(real.parent, "rev-parse", "--show-toplevel"))
        if not top:
            raise RevError(404, "That file is not in a git repository.")
        rel = real.relative_to(Path(top).resolve()).as_posix()
        # Hex only, so the value cannot be read as an option.
        got = _git(Path(top), "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")
        commit = _text(got)
        if got.returncode != 0 or not commit:
            raise RevError(404, "That repository has no such commit.")
        spec = f"{commit}:{rel}"
        if _text(_git(Path(top), "cat-file", "-t", spec)) != "blob":
            raise RevError(404, "That file was not in that commit.")
        blob = _git(Path(top), "show", spec)
        if blob.returncode != 0:
            raise RevError(404, "That file was not in that commit.")
        date = _text(_git(Path(top), "show", "-s", "--format=%cI", commit))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        raise RevError(404, "That file could not be read from git.") from None
    try:
        current = real.read_bytes() == blob.stdout
    except OSError:
        current = False
    return FileAtRev(commit=commit, short=commit[:7], date=date,
                     current=current, data=blob.stdout)


def decode(data: bytes) -> tuple[str | None, bool]:
    """(text, truncated) as core.read_text would give them; None when binary."""
    if b"\x00" in data[:512]:
        return None, False
    if len(data) > MAX_BYTES:
        return data[:MAX_BYTES].decode("utf-8", "replace"), True
    return data.decode("utf-8", "replace"), False
