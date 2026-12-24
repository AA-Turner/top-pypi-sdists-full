"""OomCounter: the out-of-memory kills counted in the cgroup a program starts in, before its start and at its end.

What tells a SIGKILL nobody chose from the OOM killer's (`_status_for_exit`; DESIGN.md, "A stop on purpose"). Unreadable
means "maybe an OOM"."""

from __future__ import annotations

import re
from pathlib import Path

from ....foundation.os_backend.ended_child import load_cgroup


class OomCounter:
    """The count when made (``baseline``) and on each `read`; None wherever it cannot be read. ``pid``: the process the
    program is started by (`program.get_starter_pid`), whose cgroup it starts in; None: not known."""

    def __init__(self, pid: int | str | None = "self", *, cgroup_root: str = "/sys/fs/cgroup") -> None:
        self._root = Path(cgroup_root)
        self._cgroup = None if pid is None else load_cgroup(pid)
        self._ended_cgroup: str | None = None
        self._path = self._find_counter(self._cgroup or "")
        self.baseline = self.read()

    def read(self) -> int | None:
        """OOM kills in that cgroup; None when there is no counter to read (no cgroup memory controller, the root
        cgroup, a cgroup that is gone, another OS). The kernel counts a kill in the dead process's own cgroup, whichever
        limit it hit: its own, one of a cgroup above, or the machine's."""
        return None if self._path is None else read_cgroup_count(self._path, "oom_kill")

    def note_end(self, cgroup: str | None) -> None:
        """The cgroup the program died in (`/proc/<pid>/cgroup`); None: not known."""
        self._ended_cgroup = cgroup

    def is_unchanged(self) -> bool:
        """Readable at both ends, no OOM kill since the baseline, and the program died where it started: one that moved to
        a cgroup of its own (`systemd-run --scope`, a container) is counted there."""
        if self.baseline is None:
            return False
        if self._ended_cgroup is not None and _get_v2_path(self._ended_cgroup) != _get_v2_path(self._cgroup or ""):
            return False
        return self.read() == self.baseline

    def _find_counter(self, text: str) -> Path | None:
        path = _get_v2_path(text)
        if path is not None and ".." not in Path(path).parts:  # `..`: outside this cgroup namespace
            group = self._root / path.lstrip("/")
            # Without a memory controller of its own, a cgroup is counted in the nearest one above that has it.
            for folder in (group, *group.parents) if group.is_dir() else ():
                if (folder / "memory.events").is_file():
                    return folder / "memory.events"
                if folder == self._root:
                    break
        for line in text.splitlines():
            _hierarchy, _, rest = line.partition(":")
            controllers, _, path = rest.partition(":")
            if "memory" in controllers.split(","):
                return self._root / "memory" / path.lstrip("/") / "memory.oom_control"
        return None


def _get_v2_path(text: str) -> str | None:
    """The `0::` line of a `/proc/<pid>/cgroup`. The v1 lines of an ended process all say `/`, so only this one compares."""
    return next((line[3:] for line in text.splitlines() if line.startswith("0::")), None)


def get_cgroup_v2_dir(
    cgroup_root: str = "/sys/fs/cgroup",
    process_cgroup: str = "/proc/self/cgroup",
    mountinfo: str = "/proc/self/mountinfo",
) -> Path | None:
    """This process's cgroup-v2 folder (its ``0::`` line), or None (v1 only, unreadable, not mounted here). A mount
    of a subtree (a container sharing the host's cgroup namespace) has that subtree's root taken off the path."""
    try:
        lines = Path(process_cgroup).read_text().splitlines()
    except Exception:  # noqa: BLE001 -- as `read`
        return None
    for line in lines:
        hierarchy, _, rest = line.partition(":")
        controllers, _, path = rest.partition(":")
        if hierarchy == "0" and controllers == "":
            mounted = _get_cgroup2_mount_root(cgroup_root, mountinfo)
            if mounted != "/" and (path == mounted or path.startswith(mounted + "/")):
                path = path[len(mounted):]
            folder = Path(cgroup_root) / path.lstrip("/")
            return folder if folder.is_dir() else None
    return None


def _get_cgroup2_mount_root(cgroup_root: str, mountinfo: str) -> str:
    """The hierarchy path mounted at ``cgroup_root`` (mountinfo's 4th field), "/" when the whole tree is (or unknown)."""
    try:
        lines = Path(mountinfo).read_text().splitlines()
    except Exception:  # noqa: BLE001 -- as `read`
        return "/"
    for line in lines:
        fields, _, tail = line.partition(" - ")
        parts = fields.split()
        if len(parts) >= 5 and _decode_mount_path(parts[4]) == cgroup_root and tail.split()[:1] == ["cgroup2"]:
            return _decode_mount_path(parts[3]).rstrip("/") or "/"
    return "/"


def _decode_mount_path(field: str) -> str:
    """mountinfo writes a space as ``\\040``, a backslash as ``\\134`` (octal escapes)."""
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match.group(1), 8)), field)


def read_cgroup_count(path: Path, name: str) -> int | None:
    """The ``name N`` line of a cgroup key-value file (``memory.events``, ``memory.stat``), or None."""
    try:
        text = path.read_text()
    except Exception:  # noqa: BLE001 -- as above
        return None
    for line in text.splitlines():
        key, _, value = line.partition(" ")
        if key == name and value.strip().isdigit():
            return int(value.strip())
    return None
