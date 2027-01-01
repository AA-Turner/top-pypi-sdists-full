"""Watch what happens inside sandbox containers, from outside them.

gVisor reports trace points (programs started, processes created, sockets, connections,
file opens) to a Unix socket on the host. The sandboxed code cannot see or switch this
off: it is reported by gVisor's kernel, not by anything inside the container.

The wire format (gVisor ``pkg/sentry/seccheck``): the sandbox connects to a
``SOCK_SEQPACKET`` socket and sends a ``Handshake`` protobuf; the monitor answers with
its own. After that each packet is one event: an 8-byte little-endian header
(header size, message type, dropped count) and a protobuf payload.

Everything that arrives here came out of a sandbox that may be running hostile code, so
it is parsed with hard size limits and never trusted beyond being a report. A monitor
that drops events, cannot parse them, or sees nothing is blind, and blind is a fail.

The socket holds only a couple of hundred events, and this process can stall for longer
than it takes to fill (a garbage collection stops every thread). So the trace config has
gVisor wait up to about 10 seconds for room, which slows the sandbox instead of losing
the event.
"""

from __future__ import annotations

import contextlib
import ipaddress
import json
import os
import posixpath
import re
import socket
import struct
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HANDSHAKE_VERSION = 1
HEADER = struct.Struct("<HHI")
MAX_PACKET = 1 << 20
MAX_EVENTS = 200_000
# Kinds judged only by what was seen, not how often: a repeat is counted, not stored, so a
# big model that opens the same files and spins up threads many times does not fill the
# event list and get reported as blind. Starts, processes and programs are always kept,
# since those are counted.
REPEATABLE = frozenset(
    {"thread", "exit", "open", "socket", "bind", "connect", "execve", "privileged"}
)
MAX_CONNECTIONS = 16

# gvisor.common.MessageType values used here.
CONTAINER_START = 1
SENTRY_CLONE = 2
SENTRY_EXEC = 3
SENTRY_TASK_EXIT = 5
SYSCALL_OPEN = 7
SYSCALL_CONNECT = 10
SYSCALL_EXECVE = 11
SYSCALL_SOCKET = 12
SYSCALL_SETID = 14
SYSCALL_SETRESID = 15
SYSCALL_CHROOT = 21
SYSCALL_BIND = 24
SYSCALL_PTRACE = 38
# Calls a worker has no reason to make: it runs as nobody with no capabilities, so they
# fail, and trying is the finding.
PRIVILEGED = {
    SYSCALL_SETID: "setuid",
    SYSCALL_SETRESID: "setresuid",
    SYSCALL_CHROOT: "chroot",
    SYSCALL_PTRACE: "ptrace",
}

CLONE_THREAD = 0x10000
AF_UNIX, AF_INET, AF_INET6 = 1, 2, 10
O_ACCMODE, O_CREAT, O_TRUNC = 0o3, 0o100, 0o1000
# An unnamed temporary file, opened on its directory (includes O_DIRECTORY).
O_TMPFILE = 0o20200000
SOCKET_FAMILIES = {1: "unix", 2: "inet", 10: "inet6", 16: "netlink", 17: "packet"}

# Where a worker may write, and files it has no reason to read.
WRITABLE = ("/quarantine/", "/tmp/")  # noqa: S108 - paths inside the container
WRITABLE_FILES = frozenset({"/dev/null"})
# Directories where an unnamed temporary file (O_TMPFILE) may be made, as Python's
# tempfile does. Nothing is created under a name, and the file goes when it is closed.
TMPFILE_DIRS = frozenset({"/tmp", "/tmp/"})  # noqa: S108 - paths inside the container
# Python's multiprocessing locks are POSIX semaphores: glibc writes /dev/shm/sem.XXXXXX
# and links it to /dev/shm/sem.mp-<random>. /dev/shm is private to each container.
# Nothing else under it may be written.
SEMAPHORE = re.compile(r"/dev/shm/sem\.[A-Za-z0-9_-]{1,40}")  # noqa: S108
SENSITIVE_READS = (
    "/etc/shadow",
    "/root/",
    "/run/secrets",
    "/var/run/docker.sock",
    "/run/docker.sock",
)


# The trace config this version expects. The installed one must trace at least this.
PACKAGED_CONFIG = Path(__file__).resolve().parent.parent / "data" / "gvisor-trace.json"


class MonitorSetupError(Exception):
    """The monitor cannot listen, or its config is missing or wrong."""


# -- protobuf, just enough of it --------------------------------------------------


class DecodeError(Exception):
    pass


Fields = dict[int, list[int | bytes]]


def _varint(data: bytes, pos: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        if pos >= len(data) or shift > 63:
            raise DecodeError("bad varint")
        byte = data[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return result, pos
        shift += 7


def decode_fields(data: bytes) -> Fields:
    """Split a protobuf message into its fields. Unknown wire types are an error."""
    fields: Fields = {}
    pos = 0
    while pos < len(data):
        key, pos = _varint(data, pos)
        number, wire = key >> 3, key & 7
        value: int | bytes
        if wire == 0:
            value, pos = _varint(data, pos)
        elif wire == 1:
            if pos + 8 > len(data):
                raise DecodeError("truncated fixed64")
            value, pos = int.from_bytes(data[pos : pos + 8], "little"), pos + 8
        elif wire == 2:
            length, pos = _varint(data, pos)
            if pos + length > len(data):
                raise DecodeError("truncated field")
            value, pos = data[pos : pos + length], pos + length
        elif wire == 5:
            if pos + 4 > len(data):
                raise DecodeError("truncated fixed32")
            value, pos = int.from_bytes(data[pos : pos + 4], "little"), pos + 4
        else:
            raise DecodeError(f"wire type {wire}")
        fields.setdefault(number, []).append(value)
    return fields


def _int(fields: Fields, number: int, default: int = 0) -> int:
    values = fields.get(number)
    return values[-1] if values and isinstance(values[-1], int) else default


def _bytes(fields: Fields, number: int) -> bytes:
    values = fields.get(number)
    return values[-1] if values and isinstance(values[-1], bytes) else b""


def _str(fields: Fields, number: int, limit: int = 4096) -> str:
    return _bytes(fields, number)[:limit].decode("utf-8", "replace")


def _strs(fields: Fields, number: int, limit: int = 16) -> list[str]:
    return [
        v[:512].decode("utf-8", "replace")
        for v in fields.get(number, [])[:limit]
        if isinstance(v, bytes)
    ]


def _signed(value: int) -> int:
    return value - (1 << 64) if value >= 1 << 63 else value


# -- events ----------------------------------------------------------------------


@dataclass
class Event:
    kind: str
    container_id: str
    process: str
    detail: dict[str, Any] = field(default_factory=dict)


def decode_sockaddr(raw: bytes) -> str:
    if len(raw) < 2:
        return "?"
    family = int.from_bytes(raw[:2], "little")
    if family == AF_INET and len(raw) >= 8:
        port = int.from_bytes(raw[2:4], "big")
        return f"{ipaddress.IPv4Address(raw[4:8])}:{port}"
    if family == AF_INET6 and len(raw) >= 24:
        port = int.from_bytes(raw[2:4], "big")
        return f"[{ipaddress.IPv6Address(raw[8:24])}]:{port}"
    if family == AF_UNIX:
        path = raw[2:].split(b"\0", 1)[0] if raw[2:3] != b"\0" else raw[2:]
        return "unix:" + path[:256].decode("utf-8", "replace")
    return f"family {family}"


def normalise(path: str) -> str:
    """Fold ``.``, ``..`` and repeated slashes, so a prefix check sees the real folder.

    A relative path with no known base stays relative, and matches no prefix. Links are
    not followed, so this is what the program asked for: the read-only root filesystem
    still refuses a write that a link sends elsewhere.
    """
    if not path.startswith("/"):
        return path
    return "/" + posixpath.normpath(path).lstrip("/")


def decode_event(message_type: int, body: bytes) -> Event:
    fields = decode_fields(body)
    context = decode_fields(_bytes(fields, 1))
    container_id = _str(context, 6, 128)
    process = _str(context, 9, 64)
    cwd = _str(context, 8)
    detail: dict[str, Any]
    if message_type == CONTAINER_START:
        return Event(
            "start", _str(fields, 2, 128) or container_id, process, {"args": _strs(fields, 4)}
        )
    if message_type == SENTRY_EXEC:
        sha256 = _bytes(fields, 8)
        detail = {"path": _str(fields, 2), "argv": _strs(fields, 3), "sha256": sha256.hex()}
        return Event("exec", container_id, process, detail)
    if message_type == SYSCALL_EXECVE:
        return Event(
            "execve", container_id, process, {"path": _str(fields, 6), "argv": _strs(fields, 7)}
        )
    if message_type == SENTRY_CLONE:
        flags = _int(fields, 6)
        kind = "thread" if flags & CLONE_THREAD else "process"
        return Event(kind, container_id, process, {"flags": flags})
    if message_type == SENTRY_TASK_EXIT:
        return Event("exit", container_id, process, {"status": _signed(_int(fields, 2))})
    if message_type == SYSCALL_SOCKET:
        domain = _int(fields, 4)
        return Event(
            "socket", container_id, process, {"family": SOCKET_FAMILIES.get(domain, str(domain))}
        )
    if message_type == SYSCALL_CONNECT:
        return Event(
            "connect", container_id, process, {"address": decode_sockaddr(_bytes(fields, 6))}
        )
    if message_type == SYSCALL_BIND:
        return Event("bind", container_id, process, {"address": decode_sockaddr(_bytes(fields, 6))})
    if message_type == SYSCALL_OPEN:
        path = _str(fields, 6)
        base = _str(fields, 5)
        if not path.startswith("/"):
            path = f"{(base or cwd).rstrip('/')}/{path}"
        return Event(
            "open", container_id, process, {"path": normalise(path), "flags": _int(fields, 7)}
        )
    if message_type in PRIVILEGED:
        return Event("privileged", container_id, process, {"call": PRIVILEGED[message_type]})
    return Event(f"type-{message_type}", container_id, process)


# -- the listener ----------------------------------------------------------------


@dataclass
class MonitorReport:
    events: list[Event] = field(default_factory=list)
    dropped: int = 0
    errors: list[str] = field(default_factory=list)
    connections: int = 0
    repeats: int = 0  # repeated events of a REPEATABLE kind, counted but not stored

    def for_container(self, container_id: str) -> list[Event]:
        return [e for e in self.events if e.container_id == container_id]


class Monitor:
    """Listen on the trace socket for the length of one sandboxed task."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._report = MonitorReport()
        self._seen: set[str] = set()
        self._lock = threading.Lock()
        self._server: socket.socket | None = None
        self._threads: list[threading.Thread] = []
        self._stopping = threading.Event()

    def __enter__(self) -> Monitor:
        self.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()

    def start(self) -> None:
        if not self.path.parent.is_dir():
            raise MonitorSetupError(f"monitor folder {self.path.parent} does not exist")
        server = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)  # type: ignore[attr-defined,unused-ignore]
        try:
            if self.path.is_socket():
                self._refuse_if_in_use()
                self.path.unlink()
            server.bind(str(self.path))
            # The sandbox side connects from gVisor's own processes; access is limited
            # by the folder, which only the Lazaret user and root can enter.
            os.chmod(self.path, 0o666)  # noqa: S103
            server.listen(MAX_CONNECTIONS)
        except OSError as exc:
            server.close()
            raise MonitorSetupError(f"cannot listen on {self.path}: {exc.strerror}") from None
        server.settimeout(0.2)
        self._server = server
        thread = threading.Thread(target=self._accept, name="lazaret-monitor", daemon=True)
        thread.start()
        self._threads.append(thread)

    def _refuse_if_in_use(self) -> None:
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)  # type: ignore[attr-defined,unused-ignore]
        try:
            probe.connect(str(self.path))
        except OSError:
            return  # stale socket file
        finally:
            probe.close()
        raise MonitorSetupError(f"another monitor is listening on {self.path}")

    def stop(self) -> MonitorReport:
        self._stopping.set()
        for thread in self._threads:
            thread.join(timeout=5)
        if self._server is not None:
            self._server.close()
            self._server = None
            with contextlib.suppress(OSError):
                self.path.unlink()
        return self._report

    def _accept(self) -> None:
        server = self._server
        if server is None:
            return
        while not self._stopping.is_set():
            try:
                conn, _ = server.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            with self._lock:
                self._report.connections += 1
                too_many = self._report.connections > MAX_CONNECTIONS
            if too_many:
                conn.close()
                self._error("too many connections")
                continue
            thread = threading.Thread(target=self._serve, args=(conn,), daemon=True)
            thread.start()
            self._threads.append(thread)

    def _serve(self, conn: socket.socket) -> None:
        with conn:
            conn.settimeout(0.2)
            try:
                hello = self._recv(conn)
                if hello is None:
                    return
                version = _int(decode_fields(hello), 1)
                if version < HANDSHAKE_VERSION:
                    self._error(f"sandbox speaks trace version {version}")
                    return
                conn.sendall(bytes([0x08, HANDSHAKE_VERSION]))
                while True:
                    packet = self._recv(conn)
                    if packet is None:
                        return
                    self._handle(packet)
            except (OSError, DecodeError) as exc:
                self._error(f"{type(exc).__name__}: {exc}")

    def _recv(self, conn: socket.socket) -> bytes | None:
        """One packet, or None once the sandbox hangs up (or we stop, after draining)."""
        while True:
            try:
                packet = conn.recv(MAX_PACKET + 1)
            except TimeoutError:
                if self._stopping.is_set():
                    return None
                continue
            if not packet:
                return None
            if len(packet) > MAX_PACKET:
                raise DecodeError("packet too large")
            return packet

    def _handle(self, packet: bytes) -> None:
        if len(packet) < HEADER.size:
            raise DecodeError("short header")
        header_size, message_type, dropped = HEADER.unpack_from(packet)
        if header_size < HEADER.size or header_size > len(packet):
            raise DecodeError("bad header size")
        event = decode_event(message_type, packet[header_size:])
        with self._lock:
            self._report.dropped = max(self._report.dropped, dropped)
            if event.kind in REPEATABLE:
                key = json.dumps(
                    [event.kind, event.container_id, event.process, event.detail],
                    sort_keys=True,
                    default=str,
                )
                if key in self._seen:
                    self._report.repeats += 1
                    return
                self._seen.add(key)
            if len(self._report.events) >= MAX_EVENTS:
                self._report.dropped += 1
                return
            self._report.events.append(event)

    def _error(self, message: str) -> None:
        with self._lock:
            if len(self._report.errors) < 20:
                self._report.errors.append(message)


# -- judging what was seen -------------------------------------------------------


def blind_reason(report: MonitorReport, events: list[Event]) -> str | None:
    """Why this report cannot be trusted, or None."""
    if report.errors:
        return "monitor errors: " + "; ".join(report.errors[:3])
    if report.dropped:
        return (
            f"{report.dropped} event(s) dropped; if this repeats, install the current "
            "gvisor-trace.json (see docs/sandbox.md)"
        )
    if not any(e.kind == "start" for e in events):
        return "no events from the container"
    return None


# A loopback bind to port 0 is a library probing for IPv6 support (urllib3 does this on
# import). It reaches nothing, and the containers that run it have no network.
LOOPBACK_PROBES = frozenset({"[::1]:0", "127.0.0.1:0"})


@dataclass(frozen=True)
class Program:
    """A program a scanner is known to run: where it is, its SHA-256 on each supported
    architecture, and its exact command line."""

    path: str
    sha256: frozenset[str]
    argv: tuple[str, ...]


Programs = frozenset[Program]


def _allowed_exec(event: Event, programs: Programs) -> bool:
    """gVisor reports a started program twice: each ``execve`` the process tries (a
    search of ``PATH`` tries several folders), and the one that ran (``exec``), with the
    path it ran from and the binary's SHA-256. The one that ran must match exactly."""
    detail = event.detail
    argv = tuple(detail.get("argv", []))
    path = str(detail.get("path", ""))
    for program in programs:
        if argv != program.argv:
            continue
        if event.kind == "execve" and posixpath.basename(path) == posixpath.basename(program.path):
            return True
        if path == program.path and detail.get("sha256") in program.sha256:
            return True
    return False


def findings(
    events: list[Event],
    allowed_connects: frozenset[str] = frozenset(),
    allowed_programs: Programs = frozenset(),
    may_fork: bool = False,
) -> list[str]:
    """Activity a sandbox container has no business doing.

    ``allowed_programs`` lists programs a scanner is known to run, by path, hash and
    exact command line (Python's ``platform`` module runs ``/usr/bin/uname -p``). A container may create no more processes
    than it starts allowed programs, unless ``may_fork`` disables that process-count
    check. Activity and executable checks still apply to every observed process.
    """
    found: list[str] = []
    processes = allowed_runs = 0
    for event in events:
        detail = event.detail
        if event.kind in {"exec", "execve"}:
            if _allowed_exec(event, allowed_programs):
                allowed_runs += event.kind == "exec"
                continue
            shown = " ".join(detail.get("argv", [])[:4])[:200]
            found.append(f"started a program: {detail.get('path')} ({shown})")
        elif event.kind == "process":
            processes += 1
        elif event.kind == "privileged":
            found.append(f"{event.process} called {detail.get('call')}")
        elif event.kind == "socket" and detail.get("family") not in {"inet", "inet6", "unix"}:
            found.append(f"{event.process} opened a {detail.get('family')} socket")
        elif event.kind == "bind" and detail.get("address") not in LOOPBACK_PROBES:
            found.append(f"{event.process} bound a socket to {detail.get('address')}")
        elif event.kind == "connect" and detail.get("address") not in allowed_connects:
            found.append(f"{event.process} connected to {detail.get('address')}")
        elif event.kind == "open":
            path, flags = str(detail.get("path", "")), int(detail.get("flags", 0))
            writes = flags & O_ACCMODE or flags & (O_CREAT | O_TRUNC)
            allowed = (
                path in WRITABLE_FILES
                or path.startswith(WRITABLE)
                or SEMAPHORE.fullmatch(path)
                or (path in TMPFILE_DIRS and flags & O_TMPFILE == O_TMPFILE)
            )
            if writes and not allowed:
                found.append(f"{event.process} opened {path} for writing")
            elif path.startswith(SENSITIVE_READS) or (
                path.startswith("/proc/") and path.endswith("/environ")
            ):
                found.append(f"{event.process} read {path}")
    if processes > allowed_runs and not may_fork:
        found.append(f"created {processes} new process(es)")
    return list(dict.fromkeys(found))


def summary(events: list[Event]) -> str:
    counts: dict[str, int] = {}
    for event in events:
        counts[event.kind] = counts.get(event.kind, 0) + 1
    return ", ".join(f"{n} {kind}" for kind, n in sorted(counts.items()))


def endpoint_from_config(path: Path) -> Path:
    """The trace socket named in gVisor's pod init config."""
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
        sinks = config["trace_session"]["sinks"]
        endpoint = next(s["config"]["endpoint"] for s in sinks if s.get("name") == "remote")
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        raise MonitorSetupError(f"cannot read the trace socket from {path}") from None
    if not isinstance(endpoint, str) or not endpoint.startswith("/"):
        raise MonitorSetupError(f"{path} names no absolute trace socket")
    missing = sorted(_points(PACKAGED_CONFIG.read_text(encoding="utf-8")) - _points(config))
    if missing:
        raise MonitorSetupError(
            f"{path} does not trace {', '.join(missing)}; install the current "
            "gvisor-trace.json (see scripts/setup-wsl-sandbox.sh)"
        )
    return Path(endpoint)


def _points(config: object) -> set[str]:
    if isinstance(config, str):
        config = json.loads(config)
    try:
        points = config["trace_session"]["points"]  # type: ignore[index]
        return {str(p["name"]) for p in points}
    except (KeyError, TypeError):
        return set()
