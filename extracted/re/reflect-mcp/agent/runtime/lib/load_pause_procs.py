# @scry.entry
# id: code.dispatch-load-pause-procs~ae951a84
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dispatch", "dispatch", "topic:load-gate", "load-gate",
#        "topic:load-pause", "load-pause", "topic:processes", "processes",
#        "scope:runtime", "runtime"]
# summary: >
#   Which processes the load pause may stop. Reads /proc, finds the
#   wakes the dispatcher started (wake.lock names the process and its
#   REFLECT_DISPATCHED_PID is its own pid), collects each wake's
#   processes (REFLECT_WAKE_PID and parent links), and picks the heavy
#   ones: test runners, Chrome, Playwright and build tools with their
#   children. Never the wake supervisor, the claude CLI, MCP servers,
#   reflect-land under the land lock or reflect-suite-run (lock and
#   dependency checks are in load_pause_peers). Also: eligible wake, heavy process,
#   pytest, chrome-headless-shell, vite, tsc, flock in fdinfo, SIGSTOP.
# rationale: >
#   Stopping the wrong process hangs every other wake, so the list of
#   what may be stopped is an allow list of CPU-heavy tools.
# applies: >
#   adding a heavy tool to the load pause, debugging why a process was
#   or was not paused, changing how wakes are recognised
# seeded_questions:
#   - "Which processes may the load pause stop?"
#   - "How does the dispatcher know it started a wake?"
#   - "Why was the test run under the land lock not paused?"
# @scry.entry.end
"""Process discovery for the load pause (/proc only, no new packages)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

#: Set by tick._exec_reflect_wake to the pid that becomes the wake.
DISPATCHED_ENV = "REFLECT_DISPATCHED_PID"
_SHELLS = {"sh", "bash", "zsh", "dash"}
_NODE_TOOLS = {"vite", "vitest", "tsc", "jest", "webpack", "rollup",
               "esbuild", "eslint", "playwright", "playwright-core"}
_BINARIES = {"pytest", "py.test", "vite", "vitest", "tsc", "esbuild",
             "rustc", "cargo", "ffmpeg"}


@dataclass
class Proc:
    pid: int
    ppid: int
    start: int
    state: str
    argv: list[str]
    env: dict = field(default_factory=dict)


@dataclass
class Wake:
    root: Path
    track: str
    instance: int
    pid: int
    start: int
    wake_id: str
    #: Processes that may be stopped.
    heavy: list[int]
    #: Every process of the wake, its supervisor included.
    members: list[int]


def _stat(pid: int) -> list[str] | None:
    try:
        raw = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return None
    return raw.rsplit(")", 1)[1].split()


def start_time(pid: int) -> int | None:
    """The kernel's start time of ``pid``: tells a reused pid apart."""
    s = _stat(pid)
    return int(s[19]) if s and s[0] != "Z" else None


def cpu_ticks(pid: int) -> int:
    s = _stat(pid)
    return int(s[11]) + int(s[12]) if s else 0


def snapshot() -> dict[int, Proc]:
    """Every process of this user that is alive."""
    out: dict[int, Proc] = {}
    uid = os.getuid()
    for entry in os.scandir("/proc"):
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != uid:
                continue
            pid = int(entry.name)
            s = _stat(pid)
            if s is None or s[0] == "Z":
                continue
            argv = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            env = {}
            for item in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0"):
                if item.startswith(b"REFLECT_"):
                    k, _, v = item.decode(errors="replace").partition("=")
                    env[k] = v
        except OSError:
            continue
        out[pid] = Proc(pid, int(s[1]), int(s[19]), s[0],
                        [a.decode(errors="replace") for a in argv if a], env)
    return out


def _base(arg: str) -> str:
    return os.path.basename(arg)


def is_heavy(argv: list[str]) -> bool:
    """A test runner, a browser or a build tool."""
    if not argv:
        return False
    name = _base(argv[0])
    if name.startswith(("chrome", "chromium", "headless_shell")):
        return True
    if name in _BINARIES:
        return True
    if name.startswith("python"):
        for i, a in enumerate(argv[1:4], 1):
            if a == "-m":
                return argv[i + 1:i + 2] == ["pytest"]
            if not a.startswith("-"):
                return _base(a) in ("pytest", "py.test")
        return False
    if name in ("node", "nodejs"):
        for a in argv[1:4]:
            if a.startswith("-"):
                continue
            if _base(a).split(".")[0] in _NODE_TOOLS:
                return True
            if re.search(r"/(node_modules|driver/package)/", a) and any(
                    f"/{t}/" in a for t in _NODE_TOOLS | {"driver"}):
                return True
    return False


def _never(p: Proc) -> bool:
    """A process whose whole subtree stays running."""
    names = {_base(a) for a in p.argv[:3]}
    if "reflect-suite-run" in names:
        return True
    # The land lock's holder: everyone queues behind it.
    return "reflect-land" in names and any(
        a in ("_lander", "_holder", "--held") for a in p.argv)


def _is_claude(p: Proc | None) -> bool:
    return bool(p and p.argv and _base(p.argv[0]) == "claude")


def wake_processes(sup: int, procs: dict[int, Proc], other_wakes: set[int],
                   own: set[int]) -> tuple[list[int], list[int]]:
    """(heavy, all) processes of the wake whose supervisor is ``sup``."""
    kids: dict[int, list[int]] = {}
    for p in procs.values():
        kids.setdefault(p.ppid, []).append(p.pid)

    def walk(pid: int, seen: set[int]):
        if pid in seen or pid not in procs:
            return
        seen.add(pid)
        for k in kids.get(pid, ()):
            walk(k, seen)

    members: set[int] = set()
    walk(sup, members)
    # Detached jobs are reparented but keep the wake's environment.
    for p in procs.values():
        if p.env.get("REFLECT_WAKE_PID") == str(sup):
            walk(p.pid, members)

    excluded: set[int] = set(own)
    for pid in members - {sup}:
        # The supervisor's own environ is the one it was exec'd with, so
        # it may name the wake that ran the dispatcher.
        p = procs[pid]
        parent = procs.get(p.ppid)
        mcp = _is_claude(parent) and p.argv and _base(p.argv[0]) not in _SHELLS
        foreign = p.env.get("REFLECT_WAKE_PID") not in (None, str(sup))
        if _never(p) or mcp or foreign or pid in other_wakes:
            walk(pid, excluded)

    heavy: set[int] = set()
    for pid in members - excluded:
        if pid != sup and is_heavy(procs[pid].argv):
            walk(pid, heavy)
    return sorted(heavy - excluded - {sup}), sorted(members - own)


def _holders(tracks: Path):
    for track in sorted(tracks.iterdir()) if tracks.is_dir() else ():
        if track.name.startswith(".") or not track.is_dir():
            continue
        yield track.name, 0, track
        inst = track / ".instances"
        for d in sorted(inst.iterdir()) if inst.is_dir() else ():
            if d.name.isdigit():
                yield track.name, int(d.name), d


def find_wakes(roots: list[Path], procs: dict[int, Proc]) -> list[Wake]:
    """The running wakes that the dispatcher started."""
    locked = []
    for root in roots:
        for track, n, folder in _holders(root / "agent" / "runtime" / "tracks"):
            try:
                pid = int((folder / "wake.lock").read_text().split()[0])
            except (OSError, ValueError, IndexError):
                continue
            if pid in procs:
                locked.append((root, track, n, pid))
    all_wakes = {pid for *_, pid in locked}
    own, pid = set(), os.getpid()
    while pid in procs and pid not in own:
        own.add(pid)
        pid = procs[pid].ppid
    out = []
    for root, track, n, pid in locked:
        p = procs[pid]
        # Under `uv run` the marked pid is the wake's parent.
        if p.env.get(DISPATCHED_ENV) not in (str(pid), str(p.ppid)):
            continue
        wake_id = next((q.env["REFLECT_WAKE_ID"] for q in procs.values()
                        if q.env.get("REFLECT_WAKE_PID") == str(pid)
                        and q.env.get("REFLECT_WAKE_ID")), "")
        out.append(Wake(root, track, n, pid, p.start, wake_id,
                        *wake_processes(pid, procs, all_wakes, own)))
    return out
