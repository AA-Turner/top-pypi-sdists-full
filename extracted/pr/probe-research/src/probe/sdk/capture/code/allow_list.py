"""AllowList: `.probeallow`, the files a person said are not keys, each pinned to its bytes (D14 d).

One file at the git toplevel (the capture root outside a repo), `sha256sum` format: `<sha256>  <path>`, the
path relative to that folder, `#` comments. A held-back file whose bytes hash to its line uploads at capture;
other bytes stay held. `probe run allow-file` writes the lines. One for a file that is not committed yet goes in the
clone's private list, `<git common dir>/info/probeallow`: git never commits or pushes it, every worktree reads it."""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import tempfile
from dataclasses import dataclass, field

from probe.foundation.safe_warn import safe_warn
from probe.generated.units import BYTES_PER_KIB

from ...errors import RosError
from .git import _common_dir

#: The file's name, beside `.probeignore`.
ALLOW_FILE = ".probeallow"
#: The private list, under the git common dir.
PRIVATE_FILE = os.path.join("info", "probeallow")
#: Bytes read at most: a few hundred lines is a lot; past this the rest is ignored.
MAX_FILE_BYTES = 256 * BYTES_PER_KIB
#: Under Probe's state folder: one lock file per `.probeallow`, so two saves never lose a line.
LOCKS_DIRNAME = "allow-locks"
#: `sha256sum`'s line: 64 hex, a space, then a space (text) or `*` (binary), then the path.
_LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")


@dataclass
class AllowList:
    """The lines of one `.probeallow` and of the private list beside it, each with its own hash for a path: either lets
    a file through. ``folder`` holds the file; ``prefix`` is the capture root relative to it (`""` when the same), so a
    capture's paths map onto the file's. ``common_dir``: the clone's git folder, None outside one."""

    folder: str
    prefix: str = ""
    shas: dict[str, str] = field(default_factory=dict)
    common_dir: str | None = None
    private_shas: dict[str, str] = field(default_factory=dict)

    @classmethod
    def load(cls, cwd: str | None = None, *, should_use_git: bool = True, common_dir: str | None = None) -> AllowList:
        """The list for a capture of ``cwd``: empty when there is no file. Bad lines are skipped, one warning a file.
        ``common_dir``: for a caller that runs no git here; git says it otherwise."""
        root = os.path.abspath(cwd or os.getcwd())
        folder = _find_folder(root) if should_use_git else root
        prefix = os.path.relpath(os.path.realpath(root), os.path.realpath(folder)).replace(os.sep, "/")
        allow = cls(folder, "" if prefix == "." else prefix, common_dir=_common_dir(root) if should_use_git else common_dir)
        allow.shas = _load_lines(allow.path)
        if allow.private_path is not None:
            allow.private_shas = _load_lines(allow.private_path)
        return allow

    @property
    def path(self) -> str:
        return os.path.join(self.folder, ALLOW_FILE)

    @property
    def private_path(self) -> str | None:
        return os.path.join(self.common_dir, PRIVATE_FILE) if self.common_dir is not None else None

    def _get_key(self, path: str) -> str:
        return f"{self.prefix}/{path}" if self.prefix else path

    def is_allowed(self, path: str, sha256: str, *, is_in_removed: bool = False) -> bool:
        """Does a line pin ``path`` (relative to the capture root) to exactly these bytes? For a hit ``is_in_removed``
        lines of its change, only the shared list's counts."""
        key = self._get_key(path)
        return self.shas.get(key) == sha256 or (not is_in_removed and self.private_shas.get(key) == sha256)

    def has_path(self, path: str) -> bool:
        """Does a line name ``path`` at all (maybe other bytes)?"""
        key = self._get_key(path)
        return key in self.shas or key in self.private_shas

    def save_line(self, path: str, sha256: str, comment: str) -> None:
        """Pin ``path`` to ``sha256`` in `.probeallow`."""
        self._save_line(self.path, self.shas, path, sha256, comment)

    def save_private_line(self, path: str, sha256: str, comment: str) -> None:
        """Pin ``path`` to ``sha256`` in the clone's private list."""
        os.makedirs(os.path.dirname(self.private_path), exist_ok=True)
        self._save_line(self.private_path, self.private_shas, path, sha256, comment)

    def _save_line(self, file: str, shas: dict[str, str], path: str, sha256: str, comment: str) -> None:
        """Replaces the path's old line (and the comment right above it) in ``file``, whose lines ``shas`` has. One
        writer at a time (`_hold_save_lock`): two saves at once each keep the other's line. Bytes that are not UTF-8 are
        kept as they are. Raises `AllowListFull` when the file would pass `MAX_FILE_BYTES`, which `load` would cut short."""
        key = self._get_key(path)
        with _hold_save_lock(file):
            try:
                with open(file, "rb") as fh:
                    lines = fh.read().decode("utf-8", "surrogateescape").splitlines()
            except FileNotFoundError:
                lines = []
            kept: list[str] = []
            for line in lines:
                match = _LINE.match(line.rstrip("\r"))
                if match is not None and match.group(2) == key:
                    if match.group(1).lower() == sha256:
                        shas[key] = sha256
                        return  # already pinned: the file stays as it is
                    if kept and kept[-1].lstrip().startswith("#"):
                        kept.pop()
                    continue
                kept.append(line)
            kept += [f"# {comment}", f"{sha256}  {key}"]
            data = ("\n".join(kept) + "\n").encode("utf-8", "surrogateescape")
            if len(data) > MAX_FILE_BYTES:
                raise AllowListFull(
                    f"{file} would be {len(data)} bytes, over the {MAX_FILE_BYTES} a capture reads: "
                    "remove lines for files you no longer need, then run this again"
                )
            _replace_file(file, data)
        shas[key] = sha256


def _load_lines(path: str) -> dict[str, str]:
    """One list's `<sha256>  <path>` lines, by path."""
    try:
        with open(path, "rb") as fh:
            text = fh.read(MAX_FILE_BYTES).decode("utf-8", "replace")
    except OSError:
        return {}
    shas: dict[str, str] = {}
    bad = 0
    for raw in text.splitlines():
        line = raw.rstrip("\r")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = _LINE.match(line)
        if match is None:
            bad += 1
            continue
        shas[match.group(2)] = match.group(1).lower()
    if bad:
        safe_warn.warn(f"{path}: skipped {bad} line(s) not in `<sha256>  <path>` form", stacklevel=3)
    return shas


class AllowListFull(RosError):
    """`.probeallow` has no room for another line: a capture reads only its first `MAX_FILE_BYTES`."""


@contextlib.contextmanager
def _hold_save_lock(allow_path: str):
    """Hold the cross-process lock for one `.probeallow` (`os_backend.flock`: Windows too). The lock file lives in
    Probe's state folder, never in the repo, named by the file's real path."""
    from probe.foundation.os_backend import os_backend
    from probe.foundation.version_policy.version_policy import state_dir

    name = hashlib.sha256(os.path.realpath(allow_path).encode("utf-8", "surrogateescape")).hexdigest()[:32]
    folder = state_dir() / LOCKS_DIRNAME
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{name}.lock", "a", encoding="utf-8") as handle:
        os_backend.flock(handle.fileno(), os_backend.LOCK_EX)
        try:
            yield
        finally:
            os_backend.flock(handle.fileno(), os_backend.LOCK_UN)


def _replace_file(path: str, data: bytes) -> None:
    """Write ``data`` to a temp file of its own in ``path``'s folder, then rename it over ``path``."""
    from probe.foundation.os_backend import os_backend

    fd, partial = tempfile.mkstemp(prefix=f"{ALLOW_FILE}.", suffix=".tmp", dir=os.path.dirname(path) or ".")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os_backend.replace(partial, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(partial)
        raise


def _find_folder(root: str) -> str:
    """The git toplevel of ``root`` (the `.probeignore` lookup), else ``root``."""
    from ...recording_rules.recording_rules import _toplevel

    return _toplevel(root) or root
