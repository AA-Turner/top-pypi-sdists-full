"""Which process a record names, across hosts and PID namespaces: (host, PID namespace, pid, start).

A pid means one process only on one host, in one PID namespace, and only while its start time
matches: a shared home (NFS, a pod's volume) holds other hosts' and other containers' pids, and
pids are reused. The one rule every "is that process alive / the same one" check uses (audit
12-13 F14, D1). Start times come from `procid`, the service's own (pid, start) rule.
"""

from __future__ import annotations

import os
import socket
import sys
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.compat.compat import StrEnum


class Liveness(StrEnum):
    ALIVE = "alive"
    GONE = "gone"
    #: Another host's or PID namespace's process, or unreadable: nothing can be said here.
    UNKNOWN = "unknown"


def get_host_name() -> str:
    """This host as process records name it (the kernel hostname, as they always have)."""
    try:
        return socket.gethostname()
    except OSError:
        return ""


def get_pid_namespace(pid: int | None = None) -> str | None:
    from probe.foundation.service_api import procid

    return procid.get_pid_namespace(pid)


def get_mount_namespace() -> str | None:
    """Which files this process sees: `mnt:[<inode>]` and the start of its pid 1. None when that cannot be told.

    The kernel gives the number of an ended namespace to the next one, so the number alone may be another container's.
    While pid 1 lives in it, its start makes it unique. In a namespace that pid 1 is not in (`apptainer exec`, a pod with
    `shareProcessNamespace`), nothing does."""
    if not sys.platform.startswith("linux"):
        return sys.platform  # it has none: every process sees the same files
    from probe.foundation.service_api import procid

    try:
        roots = [Path(f"/proc/{who}/mountinfo").read_bytes().split(b" ", 1)[0] for who in ("self", "1")]
        name = os.readlink("/proc/self/ns/mnt")
    except OSError:
        return None
    start = procid.start_time(1)
    return f"{name} {start}" if start and roots[0] == roots[1] else None  # no two mounts share an id


@dataclass(frozen=True)
class ProcessIdentity:
    #: None in a record written before hosts were recorded: judged as this host's.
    host: str | None
    #: `pid:[<inode>]`; None where the platform has none, or the record predates it.
    pid_namespace: str | None
    pid: int
    #: `procid.start_time`'s kernel start; None when unread (then the pid alone decides).
    start: str | None = None

    @classmethod
    def build_for_pid(cls, pid: int) -> "ProcessIdentity":
        """A process of this host and PID namespace, with its start time read now (none on Windows)."""
        from probe.foundation.service_api import procid

        start = None if sys.platform == "win32" else procid.start_time(pid)
        return cls(get_host_name(), get_pid_namespace(), pid, start)

    @classmethod
    def get_current(cls) -> "ProcessIdentity":
        return cls.build_for_pid(os.getpid())

    @classmethod
    def from_record(cls, record: dict) -> "ProcessIdentity | None":
        """The identity a record's `pid`, `host`, `pidns` and `start` fields hold; None when it names no pid."""
        try:
            pid = int(record.get("pid"))
        except (TypeError, ValueError, AttributeError, OverflowError):
            return None
        if pid <= 0:
            return None
        start = record.get("start")
        return cls(_get_text_or_none(record.get("host")), _get_text_or_none(record.get("pidns")), pid,
                   start if isinstance(start, str) and start else None)

    def to_record(self) -> dict:
        """The fields `from_record` reads, for a JSON file other processes judge."""
        return {"pid": self.pid, "host": self.host, "pidns": self.pid_namespace, "start": self.start}

    def is_local(self) -> bool:
        """Was it recorded on this host, in this PID namespace: the only place its pid means anything?"""
        if self.host is not None and self.host != get_host_name():
            return False
        return self.pid_namespace is None or self.pid_namespace == get_pid_namespace()

    def get_liveness(self) -> Liveness:
        from probe.foundation.service_api import procid

        if not self.is_local():
            return Liveness.UNKNOWN
        if self.start is None or self.pid < 1 or sys.platform == "win32":
            return _probe_pid(self.pid)
        if self.pid == 1:  # `procid.alive` reads pid 1 as gone; a restarted container reuses its number
            info = procid.proc(1)
            if info is None:
                return _probe_pid(1)
            return Liveness.ALIVE if info.start == self.start else Liveness.GONE
        try:
            alive = procid.alive(self.pid, self.start)
        except (OverflowError, ValueError):  # a damaged record's pid
            return Liveness.UNKNOWN
        if alive is None:
            return Liveness.UNKNOWN
        return Liveness.ALIVE if alive else Liveness.GONE


def _probe_pid(pid: int) -> Liveness:
    """By pid alone: `os_backend.probe_pid`, never `os.kill(pid, 0)` (which kills on Windows)."""
    from probe.foundation.os_backend import os_backend

    try:
        os_backend.probe_pid(pid)
    except ProcessLookupError:
        return Liveness.GONE
    except PermissionError:
        return Liveness.ALIVE  # alive under another user
    except (OSError, OverflowError, ValueError):
        return Liveness.UNKNOWN
    return Liveness.ALIVE


def _get_text_or_none(value) -> str | None:
    return value if isinstance(value, str) and value else None
