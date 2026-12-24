"""One held-back file's own patch, made when the person allows it (`probe run allow-file`, agent feedback D75): the
run's commit to the file as it is now. Nobody scans it: allowing it was the answer to the scan."""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass

from ..code import SnapshotError
from .patch import PackedDiff, build_sections, pack_diff
from .repository import open_repository

_TIMEOUT_SECONDS = 60.0


@dataclass(frozen=True)
class HeldFilePatch:
    """``sha256`` and ``size`` are the file's as git stores it: what a `.probeallow` line pins."""

    packed: PackedDiff
    sha256: str
    size: int


def build_held_file_patch(root: str, path: str, base_commit: str, *, folder: str = "", is_fenced: bool = False) -> HeldFilePatch:
    """The patch of ``path`` in the repository at ``root``. ``folder`` is where that repository sits in the outer one,
    so the patch applies from the outer one's root. Raises `SnapshotError` when there is none to make."""
    reader = open_repository(root, deadline=time.monotonic() + _TIMEOUT_SECONDS, is_fenced=is_fenced)
    if reader is None or os.path.realpath(reader.paths.root) != os.path.realpath(root):
        if reader is not None:
            reader.close()
        raise SnapshotError(f"{root} is not the git repository the run started in")
    try:
        if not reader.read_text("rev-parse", "--verify", "-q", f"{base_commit}^{{commit}}"):
            raise SnapshotError(f"the run's commit {base_commit[:12]} is not in {root}: `git fetch` there, then try again")
        name = reader.list_paths("check-attr", "-z", "filter", "--", path)[-1]
        if is_fenced and name not in ("unspecified", "unset", "set", "lfs"):
            # Unfiltered, its bytes may be the very thing the filter keeps out of git (git-crypt).
            raise SnapshotError(f"{path} needs the git filter {name}, which Probe does not run here: commit the file instead")
        reader.run("read-tree", base_commit)
        reader.run("update-index", "--add", "--replace", "-z", "--stdin", stdin=os.fsencode(path) + b"\0")
        tree = reader.run("write-tree", "--missing-ok").decode().strip()
        sections = build_sections(reader, base_commit, tree, folder=folder)
        if not sections:
            raise SnapshotError(f"{path} is the same in commit {base_commit[:12]}, which the run already names")
        (oid,) = [section.change.new_oid for section in sections if section.change.path == path]
        data = reader.read_blobs([oid])[oid]
        return HeldFilePatch(pack_diff(sections), hashlib.sha256(data).hexdigest(), len(data))
    finally:
        reader.close()
