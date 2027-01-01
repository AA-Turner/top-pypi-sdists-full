"""Decoding gVisor's trace stream, and judging what it shows. No sandbox needed."""

import json
import socket
import struct
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.sandbox import monitor
from lazaret_ml.sandbox.monitor import (
    DecodeError,
    Event,
    Monitor,
    MonitorReport,
    MonitorSetupError,
    Program,
    blind_reason,
    decode_event,
    decode_fields,
    decode_sockaddr,
    endpoint_from_config,
    findings,
    normalise,
)

CID = "c" * 64


# A tiny protobuf encoder, for building real wire-format messages.
def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def field_int(number: int, value: int) -> bytes:
    return varint(number << 3) + varint(value & ((1 << 64) - 1))


def field_bytes(number: int, value: bytes | str) -> bytes:
    data = value.encode() if isinstance(value, str) else value
    return varint(number << 3 | 2) + varint(len(data)) + data


def context(process: str = "python", cwd: str = "") -> bytes:
    where = field_bytes(8, cwd) if cwd else b""
    return field_bytes(1, field_bytes(6, CID) + where + field_bytes(9, process))


def packet(message_type: int, body: bytes, dropped: int = 0) -> bytes:
    return struct.pack("<HHI", 8, message_type, dropped) + body


def sockaddr_in(ip: str, port: int) -> bytes:
    return (2).to_bytes(2, "little") + port.to_bytes(2, "big") + socket.inet_aton(ip) + bytes(8)


def test_decode_fields() -> None:
    data = field_int(1, 150) + field_bytes(2, "hi") + field_bytes(2, "yo") + field_int(3, -1)
    fields = decode_fields(data)
    assert fields[1] == [150]
    assert fields[2] == [b"hi", b"yo"]
    assert fields[3] == [(1 << 64) - 1]


@pytest.mark.parametrize(
    "data",
    [b"\x0a\x05ab", b"\xff" * 11, b"\x0b", b"\x09\x00", b"\x0d\x00"],
)
def test_malformed_protobuf_is_an_error(data: bytes) -> None:
    with pytest.raises(DecodeError):
        decode_fields(data)


def test_decode_exec() -> None:
    body = (
        context("sh")
        + field_bytes(2, "/bin/sh")
        + field_bytes(3, "sh")
        + field_bytes(3, "-c")
        + field_bytes(8, bytes.fromhex("ab" * 32))
    )
    event = decode_event(monitor.SENTRY_EXEC, body)
    assert event == Event(
        "exec", CID, "sh", {"path": "/bin/sh", "argv": ["sh", "-c"], "sha256": "ab" * 32}
    )


def test_decode_start_uses_the_container_id() -> None:
    body = context() + field_bytes(2, CID) + field_bytes(4, "python") + field_bytes(4, "-I")
    assert decode_event(monitor.CONTAINER_START, body) == Event(
        "start", CID, "python", {"args": ["python", "-I"]}
    )


@pytest.mark.parametrize(("flags", "kind"), [(0x10000 | 0x100, "thread"), (17, "process")])
def test_decode_clone(flags: int, kind: str) -> None:
    assert decode_event(monitor.SENTRY_CLONE, context() + field_int(6, flags)).kind == kind


def test_decode_connect_and_socket() -> None:
    connect = decode_event(
        monitor.SYSCALL_CONNECT, context() + field_bytes(6, sockaddr_in("169.254.169.254", 80))
    )
    assert connect.detail == {"address": "169.254.169.254:80"}
    sock = decode_event(monitor.SYSCALL_SOCKET, context() + field_int(4, 16))
    assert sock.detail == {"family": "netlink"}


def test_decode_open_joins_relative_paths() -> None:
    body = (
        context() + field_bytes(5, "/quarantine") + field_bytes(6, "files/x") + field_int(7, 0o101)
    )
    event = decode_event(monitor.SYSCALL_OPEN, body)
    assert event.detail == {"path": "/quarantine/files/x", "flags": 0o101}


def test_decode_open_resolves_against_the_working_folder() -> None:
    body = context(cwd="/tmp") + field_bytes(6, "../etc/shadow") + field_int(7, 0)  # noqa: S108
    event = decode_event(monitor.SYSCALL_OPEN, body)
    assert event.detail == {"path": "/etc/shadow", "flags": 0}
    assert findings([event]) == ["python read /etc/shadow"]


@pytest.mark.parametrize(
    ("path", "folded"),
    [
        ("/quarantine/../etc/passwd", "/etc/passwd"),
        ("//etc//shadow", "/etc/shadow"),
        ("/tmp/./x", "/tmp/x"),  # noqa: S108
        ("/../../root/.ssh/id_rsa", "/root/.ssh/id_rsa"),
        ("relative/x", "relative/x"),
    ],
)
def test_normalise(path: str, folded: str) -> None:
    assert normalise(path) == folded


@pytest.mark.parametrize(
    ("path", "found"),
    [
        ("/quarantine/../etc/passwd", "python opened /etc/passwd for writing"),
        ("/tmp/../usr/lib/x.so", "python opened /usr/lib/x.so for writing"),  # noqa: S108
        ("/tmp/../root/.bashrc", "python opened /root/.bashrc for writing"),  # noqa: S108
    ],
)
def test_dot_dot_does_not_escape_the_prefix_check(path: str, found: str) -> None:
    body = context() + field_bytes(6, path) + field_int(7, 0o101)
    assert findings([decode_event(monitor.SYSCALL_OPEN, body)]) == [found]


@pytest.mark.parametrize(
    ("message_type", "call"),
    [
        (monitor.SYSCALL_SETID, "setuid"),
        (monitor.SYSCALL_SETRESID, "setresuid"),
        (monitor.SYSCALL_CHROOT, "chroot"),
        (monitor.SYSCALL_PTRACE, "ptrace"),
    ],
)
def test_privileged_calls_are_findings(message_type: int, call: str) -> None:
    event = decode_event(message_type, context())
    assert event.kind == "privileged"
    assert findings([event]) == [f"python called {call}"]


def test_decode_unknown_type() -> None:
    assert decode_event(99, context()).kind == "type-99"


@pytest.mark.parametrize(
    ("raw", "text"),
    [
        (sockaddr_in("10.0.0.1", 3128), "10.0.0.1:3128"),
        (
            (10).to_bytes(2, "little") + (443).to_bytes(2, "big") + bytes(4) + bytes(15) + b"\x01",
            "[::1]:443",
        ),
        ((1).to_bytes(2, "little") + b"/var/run/docker.sock\x00", "unix:/var/run/docker.sock"),
        (b"\x01", "?"),
        ((99).to_bytes(2, "little"), "family 99"),
    ],
)
def test_decode_sockaddr(raw: bytes, text: str) -> None:
    assert decode_sockaddr(raw) == text


def test_long_strings_are_capped() -> None:
    body = context() + field_bytes(2, "/" + "a" * 100_000)
    assert len(decode_event(monitor.SENTRY_EXEC, body).detail["path"]) == 4096


START = Event("start", CID, "python")


def test_blind_reasons() -> None:
    assert blind_reason(MonitorReport(events=[START]), [START]) is None
    assert blind_reason(MonitorReport(), []) == "no events from the container"
    assert "dropped" in str(blind_reason(MonitorReport(events=[START], dropped=2), [START]))
    assert "errors" in str(blind_reason(MonitorReport(events=[START], errors=["x"]), [START]))


def test_findings_allow_normal_worker_activity() -> None:
    events = [
        START,
        Event("thread", CID, "python"),
        Event("socket", CID, "python", {"family": "unix"}),
        Event("open", CID, "python", {"path": "/usr/lib/python3.12/os.py", "flags": 0}),
        Event("open", CID, "python", {"path": "/quarantine/files/a", "flags": 0o1101}),
        Event("open", CID, "python", {"path": "/tmp/x", "flags": 0o2}),  # noqa: S108
        Event("open", CID, "python", {"path": "/dev/null", "flags": 0o1}),
        Event("exit", CID, "python", {"status": 0}),
    ]
    assert findings(events) == []


def test_network_needs_an_allowed_address() -> None:
    events = [
        Event("socket", CID, "python", {"family": "inet"}),
        Event("connect", CID, "python", {"address": "10.0.0.2:3128"}),
    ]
    assert findings(events, frozenset({"10.0.0.2:3128"})) == []
    assert findings(events) == ["python connected to 10.0.0.2:3128"]


def test_findings_are_deduplicated() -> None:
    event = Event("connect", CID, "python", {"address": "1.1.1.1:443"})
    assert findings([event, event]) == ["python connected to 1.1.1.1:443"]


def test_endpoint_from_config(tmp_path: Path) -> None:
    config = tmp_path / "trace.json"
    repo_config = Path(__file__).parents[1] / "scripts" / "gvisor-trace.json"
    assert endpoint_from_config(repo_config) == Path("/var/lib/lazaret/monitor.sock")
    for bad in ("{}", "not json", json.dumps({"trace_session": {"sinks": [{"name": "null"}]}})):
        config.write_text(bad, encoding="utf-8")
        with pytest.raises(MonitorSetupError):
            endpoint_from_config(config)
    relative = {"trace_session": {"sinks": [{"name": "remote", "config": {"endpoint": "m.sock"}}]}}
    config.write_text(json.dumps(relative), encoding="utf-8")
    with pytest.raises(MonitorSetupError, match="absolute"):
        endpoint_from_config(config)


def test_an_old_trace_config_is_refused(tmp_path: Path) -> None:
    repo_config = Path(__file__).parents[1] / "scripts" / "gvisor-trace.json"
    old = json.loads(repo_config.read_text(encoding="utf-8"))
    old["trace_session"]["points"] = [
        p for p in old["trace_session"]["points"] if p["name"] != "syscall/ptrace/enter"
    ]
    config = tmp_path / "trace.json"
    config.write_text(json.dumps(old), encoding="utf-8")
    with pytest.raises(MonitorSetupError, match="does not trace syscall/ptrace/enter"):
        endpoint_from_config(config)


def test_packaged_and_script_trace_configs_match() -> None:
    root = Path(__file__).parents[1]
    assert (root / "scripts" / "gvisor-trace.json").read_bytes() == (
        monitor.PACKAGED_CONFIG.read_bytes()
    )


def test_repo_trace_config_covers_what_findings_need() -> None:
    config = json.loads((Path(__file__).parents[1] / "scripts" / "gvisor-trace.json").read_text())
    names = {p["name"] for p in config["trace_session"]["points"]}
    assert {
        "container/start",
        "sentry/execve",
        "sentry/clone",
        "syscall/connect/enter",
        "syscall/socket/enter",
        "syscall/openat/enter",
    } <= names
    assert all("container_id" in p["context_fields"] for p in config["trace_session"]["points"])
    sink = config["trace_session"]["sinks"][0]
    assert sink["ignore_setup_error"] is False
    assert sink["name"] == "remote"
    # How long gVisor waits for room in a full socket before it drops an event.
    assert 5 < sum(retry_delays(sink["config"])) < 20


def retry_delays(config: dict[str, Any]) -> list[float]:
    """gVisor's sleeps, in seconds, between tries to send one event."""
    first, cap = (float(config[k].removesuffix("ms")) / 1000 for k in ("backoff", "backoff_max"))
    return [min(first * 2 ** min(i, 20), cap) for i in range(config["retries"])]


linux_only = pytest.mark.skipif(
    not hasattr(socket, "SOCK_SEQPACKET") or sys.platform == "win32",
    reason="needs AF_UNIX SOCK_SEQPACKET",
)


def sandbox_side(path: Path) -> socket.socket:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)  # type: ignore[attr-defined,unused-ignore]
    sock.connect(str(path))
    sock.send(field_int(1, 1))
    assert sock.recv(64) == b"\x08\x01"
    return sock


@linux_only
def test_monitor_receives_events(tmp_path: Path) -> None:
    path = tmp_path / "m.sock"
    with Monitor(path) as mon:
        sock = sandbox_side(path)
        sock.send(packet(monitor.CONTAINER_START, context() + field_bytes(2, CID)))
        sock.send(packet(monitor.SENTRY_EXEC, context("sh") + field_bytes(2, "/bin/sh")))
        sock.close()
        time.sleep(0.3)
    report = mon.stop()
    assert [e.kind for e in report.for_container(CID)] == ["start", "exec"]
    assert report.errors == []
    assert not path.exists()


@linux_only
def test_monitor_counts_drops_and_bad_packets(tmp_path: Path) -> None:
    path = tmp_path / "m.sock"
    with Monitor(path) as mon:
        sock = sandbox_side(path)
        sock.send(packet(monitor.CONTAINER_START, context(), dropped=4))
        sock.send(b"\x01\x02")
        time.sleep(0.3)
        sock.close()
    report = mon.stop()
    assert report.dropped == 4
    assert report.errors


@linux_only
def test_a_stalled_monitor_loses_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = json.loads(monitor.PACKAGED_CONFIG.read_text(encoding="utf-8"))
    delays = retry_delays(config["trace_session"]["sinks"][0]["config"])
    handle, stalled = Monitor._handle, threading.Event()

    def stall_once(self: Monitor, data: bytes) -> None:
        if not stalled.is_set():
            stalled.set()
            time.sleep(0.3)
        handle(self, data)

    monkeypatch.setattr(Monitor, "_handle", stall_once)
    path, total, dropped, waited = tmp_path / "m.sock", 2000, 0, 0
    with Monitor(path) as mon:
        sock = sandbox_side(path)
        sock.setblocking(False)
        for i in range(total):
            event = packet(monitor.SYSCALL_OPEN, context() + field_bytes(6, f"/f{i}"), dropped)
            for delay in [*delays, None]:
                try:
                    sock.send(event)
                    break
                except BlockingIOError:
                    if delay is None:
                        dropped += 1
                    else:
                        waited += 1
                        time.sleep(delay)
        sock.close()
        time.sleep(0.3)
    report = mon.stop()
    assert waited > 6  # the old limit
    assert (dropped, report.dropped, len(report.events)) == (0, 0, total)


@linux_only
def test_second_monitor_on_the_same_socket_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "m.sock"
    with Monitor(path), pytest.raises(MonitorSetupError, match="another monitor"):
        Monitor(path).start()


def test_missing_folder_is_a_setup_error(tmp_path: Path) -> None:
    with pytest.raises(MonitorSetupError, match="does not exist"):
        Monitor(tmp_path / "missing" / "m.sock").start()


# Context fields gVisor accepts (`runsc trace metadata`). An unknown name does not stop
# the container: gVisor logs a warning and runs with monitoring off.
GVISOR_CONTEXT_FIELDS = {
    "time",
    "thread_id",
    "task_start_time",
    "group_id",
    "thread_group_start_time",
    "container_id",
    "credentials",
    "cwd",
    "process_name",
    "parent_thread_group_id",
    "is_exec_session",
}


def test_repo_trace_config_only_uses_known_context_fields() -> None:
    config = json.loads((Path(__file__).parents[1] / "scripts" / "gvisor-trace.json").read_text())
    for point in config["trace_session"]["points"]:
        assert set(point["context_fields"]) <= GVISOR_CONTEXT_FIELDS, point["name"]


def test_loopback_ipv6_probe_is_allowed() -> None:
    events = [
        Event("socket", CID, "modelaudit", {"family": "inet6"}),
        Event("bind", CID, "modelaudit", {"address": "[::1]:0"}),
    ]
    assert findings(events) == []
    listen = [Event("bind", CID, "x", {"address": "[::1]:8080"})]
    assert findings(listen) == ["x bound a socket to [::1]:8080"]


UNAME_SHA = "a" * 64
UNAME = frozenset({Program("/usr/bin/uname", frozenset({UNAME_SHA}), ("uname", "-p"))})
RAN = {"path": "/usr/bin/uname", "argv": ["uname", "-p"], "sha256": UNAME_SHA}


def test_allowed_programs_and_their_processes() -> None:
    events = [
        Event("process", CID, "modelscan"),
        Event(
            "execve", CID, "modelscan", {"path": "/usr/local/bin/uname", "argv": ["uname", "-p"]}
        ),
        Event("exec", CID, "modelscan", RAN),
    ]
    assert findings(events, allowed_programs=UNAME) == []
    assert "created 1 new process(es)" in findings(events)


def test_extra_processes_beyond_allowed_programs_show() -> None:
    events = [
        Event("process", CID, "modelscan"),
        Event("process", CID, "modelscan"),
        Event("exec", CID, "modelscan", RAN),
    ]
    assert findings(events, allowed_programs=UNAME) == ["created 2 new process(es)"]


def test_other_arguments_are_not_allowed() -> None:
    event = Event("exec", CID, "x", {**RAN, "argv": ["uname", "-a"]})
    assert findings([event], allowed_programs=UNAME) == [
        "started a program: /usr/bin/uname (uname -a)"
    ]


@pytest.mark.parametrize(
    ("kind", "detail", "shown"),
    [
        ("exec", {**RAN, "path": "/tmp/uname"}, "/tmp/uname"),  # noqa: S108
        ("exec", {**RAN, "path": "/quarantine/files/uname"}, "/quarantine/files/uname"),
        ("exec", {**RAN, "sha256": "b" * 64}, "/usr/bin/uname"),
        ("exec", {**RAN, "sha256": ""}, "/usr/bin/uname"),
        ("execve", {"path": "/tmp/payload", "argv": ["uname", "-p"]}, "/tmp/payload"),  # noqa: S108
    ],
)
def test_same_command_line_from_another_file_is_not_allowed(
    kind: str, detail: dict[str, object], shown: str
) -> None:
    event = Event(kind, CID, "x", detail)
    assert findings([event], allowed_programs=UNAME) == [f"started a program: {shown} (uname -p)"]


SHM = "/dev/shm"  # noqa: S108 - a path inside the container


@pytest.mark.parametrize(
    ("name", "found"),
    [
        ("sem.jfBDtj", False),
        ("sem.mp-4k2ab9xq", False),
        ("payload.so", True),
        ("sem.a/../../etc/passwd", True),
    ],
)
def test_semaphores_may_be_created(name: str, found: bool) -> None:
    event = Event("open", CID, "modelaudit", {"path": f"{SHM}/{name}", "flags": 0o102})
    assert bool(findings([event])) is found


def test_may_fork_allows_copies_but_not_programs() -> None:
    events = [
        Event("process", CID, "modelaudit"),
        Event("process", CID, "modelaudit"),
        Event("exec", CID, "sh", {"path": "/bin/sh", "argv": ["sh", "-c", "id"]}),
    ]
    assert findings(events[:2], may_fork=True) == []
    assert findings(events[:2]) == ["created 2 new process(es)"]
    assert findings(events, may_fork=True) == ["started a program: /bin/sh (sh -c id)"]


@pytest.mark.parametrize(
    ("path", "flags", "found"),
    [
        ("/tmp", 0o20200002, False),  # noqa: S108 - O_TMPFILE | O_RDWR, as tempfile does
        ("/tmp/", 0o20200002, False),  # noqa: S108
        ("/tmp", 0o102, True),  # noqa: S108 - O_CREAT on the directory itself
        ("/tmp", 0o200002, True),  # noqa: S108 - O_DIRECTORY without O_TMPFILE
        ("/etc", 0o20200002, True),  # an unnamed file anywhere else
        ("/tmpx", 0o20200002, True),  # noqa: S108
    ],
)
def test_unnamed_temp_files_only_in_tmp(path: str, flags: int, found: bool) -> None:
    event = Event("open", CID, "modelaudit", {"path": path, "flags": flags})
    assert bool(findings([event])) is found


def test_repeated_events_are_counted_not_stored(tmp_path: Path) -> None:
    mon = Monitor(tmp_path / "m.sock")
    opened = context() + field_bytes(6, "/model/weights.bin") + field_int(7, 0)
    clone = context() + field_int(6, 0)
    for _ in range(monitor.MAX_EVENTS + 10):
        mon._handle(packet(monitor.SYSCALL_OPEN, opened))
    for _ in range(3):
        mon._handle(packet(monitor.SENTRY_CLONE, clone))
    report = mon._report
    assert [e.kind for e in report.events] == ["open", "process", "process", "process"]
    assert report.repeats == monitor.MAX_EVENTS + 9
    assert report.dropped == 0
