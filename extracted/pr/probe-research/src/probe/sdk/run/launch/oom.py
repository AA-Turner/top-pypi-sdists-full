"""OomCounter: the out-of-memory kills counted in this process's cgroup, at start and now.

What tells a SIGKILL nobody chose from the OOM killer's (`_status_for_exit`): cgroup v2
``memory.events`` ``oom_kill`` (hierarchical) or v1 ``memory.oom_control`` ``oom_kill``. A child
starts in its launcher's cgroup; unreadable means "maybe an OOM"."""

from __future__ import annotations

import re
from pathlib import Path


class OomCounter:
    """The count when made (``baseline``) and on each `read`; None wherever it cannot be read."""

    def __init__(
        self, *, cgroup_root: str = "/sys/fs/cgroup", process_cgroup: str = "/proc/self/cgroup"
    ) -> None:
        self._root = Path(cgroup_root)
        self._process_cgroup = Path(process_cgroup)
        self.baseline = self.read()

    def read(self) -> int | None:
        """OOM kills in this process's cgroup and below; None when there is no counter to read
        (no cgroup memory controller, the root cgroup, another OS)."""
        try:
            lines = self._process_cgroup.read_text().splitlines()
        except Exception:  # noqa: BLE001 -- unreadable (or not text) is "maybe an OOM"
            return None
        for line in lines:
            hierarchy, _, rest = line.partition(":")
            controllers, _, path = rest.partition(":")
            if hierarchy == "0" and controllers == "":
                count = read_cgroup_count(self._root / path.lstrip("/") / "memory.events", "oom_kill")
            elif "memory" in controllers.split(","):
                count = read_cgroup_count(
                    self._root / "memory" / path.lstrip("/") / "memory.oom_control", "oom_kill"
                )
            else:
                continue
            if count is not None:
                return count
        return None

    def is_unchanged(self) -> bool:
        """Readable at both ends, and no OOM kill since the baseline."""
        if self.baseline is None:
            return False
        return self.read() == self.baseline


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
