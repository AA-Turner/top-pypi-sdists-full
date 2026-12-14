"""Multiplexer that runs web + worker + scheduler as ONE supervised group.

Closes the bad-UX-of-split-mode documented 2026-05-24: `agntspace
install-daemon --mode split` registers THREE OS-level scheduler entries
(one per kind), so logon autostart fires three separate console windows.
Three processes is correct for crash isolation + role separation; three
windows is not.

This module is the engine behind `agntspace start-all`. Spawns the
three children (web/worker/scheduler) with `--no-supervise`, streams
their stdout + stderr to ONE terminal with `[web]` / `[worker]` /
`[scheduler]` prefixes, supervises crashes per-child with the same
budget the singleton supervisor uses, and propagates Ctrl-C cleanly
across the whole group.

Design choices:

- **Threads, not asyncio.** Each child has 2 reader threads (stdout
  + stderr) that block on `readline()` and forward to a shared output
  queue. A single drain thread serializes prints so two children
  writing simultaneously don't interleave mid-line. Asyncio with
  `create_subprocess_exec` would be cleaner Python, but the GIL is
  fine here — we're forwarding bytes, not computing — and threading
  composes naturally with `subprocess.Popen`.

- **Per-child crash budget.** Each kind has its own deque of crash
  timestamps + budget. One child crash-looping doesn't drag the
  other two down; the crashed kind just gets killed + the
  multiplexer exits 1 with a clear message. This matches the
  singleton supervisor's "5 crashes in 5 minutes → give up" rule.

- **Per-mode lock at .lock-supervisor-multiplexed.** Two
  `start-all` invocations would each spawn 3 children → 2 of the
  second invocation's 3 children would lose `.lock-{kind}` at
  lifespan time. The multiplexer takes its own supervisor lock up
  front to fail fast (rc=2) on the duplicate case, same shape as
  the singleton supervisor's per-mode lock from 2026-05-23.

- **Pure functions live separately from threading.** The line
  formatting + crash classification helpers are pure and tested
  without spawning real subprocesses. The orchestrator class
  composes them.

Out of scope for v1:
- Health-check-aware respawn (today we respawn on ANY crash; if a
  child has a config bug it'll crash-loop until the budget breaks)
- Per-child structured log files (children already write to
  ~/.agntspace/logs/agntspace.log; the multiplexer just streams to
  terminal for human-readable supervision)
- Restart-on-config-change (Phase 2.5 maybe)
"""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import IO

from agntspace.infra.ports import pids_listening_on, port_is_free, wait_port_free
from agntspace.infra.self_restart import RESTART_EXIT_CODE


def _is_real_process(proc: object) -> bool:
    """A real OS process — never a test double, and never anything spawned
    while ``subprocess.Popen`` itself is patched (the orchestrator tests do
    that): only a real process has a tree to kill and a port to prove."""
    popen = subprocess.Popen
    return isinstance(popen, type) and isinstance(proc, popen)


def _terminate_tree(proc: subprocess.Popen) -> None:
    """Stop a child AND everything under it.

    Every child is a LAUNCHER — ``agntspace web --no-supervise`` runs the
    server as its own child (``cli._exec_split_start``) — so terminating
    the child alone leaves the server holding the port. Measured live
    2026-09-08: a group restart terminated the three launchers, two
    ``pythonw`` servers kept 8001/8002, every respawn died at bind time,
    the crash-loop breaker fired and the multiplexer shut the stack down.
    Windows: ``taskkill /T`` (TerminateProcess has no cascade and cannot
    be caught). POSIX: SIGTERM, which the launcher forwards to its child
    (``cli._relay_child``). Only a real Popen is a tree — a test double
    gets a plain terminate."""
    from agntspace.infra.process_tree import terminate_tree

    # The one implementation, shared with the video editor's FFmpeg cancel.
    terminate_tree(proc, tree=_is_real_process(proc))


def _between_boots():
    """The hook every supervisor runs with no child alive (a staged vault
    import). Indirected so a test can watch it fire."""
    from agntspace.infra.vault_move import apply_between_boots

    return apply_between_boots()

# arch:deterministic — multiplexer crash-budget thresholds. Same
# values the singleton supervisor uses; deliberately matched so a
# multiplexed deployment can't outlast a singleton deployment.
_CRASH_MAX_IN_WINDOW: int = 5
_CRASH_WINDOW_SECONDS: float = 300.0
_BACKOFF_SCHEDULE: tuple[int, ...] = (1, 2, 5, 10, 30)

# arch:deterministic — deliberate-restart budget (rc == RESTART_EXIT_CODE,
# the infra.self_restart sentinel: self-update / setup-complete / vault-move).
# These respawn immediately and do NOT burn the crash budget, but a
# pathological restart LOOP is still a bug — cap it generously.
_RESTART_MAX_IN_WINDOW: int = 10

# arch:deterministic — termination cascade timeouts (graceful → hard).
_GRACEFUL_SHUTDOWN_SECONDS: float = 10.0
_HARD_KILL_GRACE_SECONDS: float = 3.0
# How long a stopped child's PORT may stay bound before the restart is
# called off: the launcher's exit is not the server's exit (see
# _terminate_tree), and a bound port is the one fact that says a server
# is still alive.
_PORT_RELEASE_SECONDS: float = 20.0

# arch:deterministic — live-port probe (structural safety net, not strategy).
# A running child whose port refuses connections is a failure the process
# table cannot show: measured 2026-12-13, the web process lost port 8000 to
# an event-loop accept failure and stayed alive. A busy server still accepts
# (the kernel queues the connection), so only a missing listener refuses.
# Probed only after this boot's port has answered once, so a slow start is
# never mistaken for a dead port.
_PORT_PROBE_INTERVAL_SECONDS: float = 30.0
_PORT_REFUSALS_BEFORE_RESTART: int = 3

_MULTIPLEXED_KINDS: tuple[str, ...] = ("web", "worker", "scheduler")  # arch:deterministic — closed enum, fourth kind requires deliberate code change (child spec + lock entry + daemon installer plumbing)


# ──────────────────────────────────────────────────────────────────
# Pure helpers — testable without spawning subprocesses
# ──────────────────────────────────────────────────────────────────


def format_prefixed_line(kind: str, line: str, *, use_color: bool) -> str:
    """Render one child line with a colored `[kind]` prefix.

    Pure function — no I/O, no terminal detection. Caller decides
    whether `use_color` is True based on the actual output stream.

    ``line`` is the raw text the child wrote (without trailing
    newline). ``kind`` is one of ``_MULTIPLEXED_KINDS``. Returns the
    formatted string ready for ``print``.
    """
    # Per-kind ANSI color. Unknown kinds get plain white.
    _COLORS = {
        "web": "\x1b[36m",        # cyan
        "worker": "\x1b[35m",     # magenta
        "scheduler": "\x1b[33m",  # yellow
    }
    reset = "\x1b[0m"
    tag = f"[{kind}]"
    if use_color and kind in _COLORS:
        tag = f"{_COLORS[kind]}{tag}{reset}"
    return f"{tag} {line}"


def should_respawn(crashes: deque[float], *, now: float) -> bool:
    """Decide whether a child should be respawned based on its crash
    history. Pure — no clock dependency at call time (caller passes
    `now`).

    Drops timestamps outside the rolling window. Returns False if the
    child has crashed too many times in the window — the multiplexer
    will then shut down the whole group.
    """
    while crashes and (now - crashes[0]) > _CRASH_WINDOW_SECONDS:
        crashes.popleft()
    return len(crashes) < _CRASH_MAX_IN_WINDOW


def backoff_seconds(crash_count_in_window: int) -> int:
    """Backoff before respawn. Pure — index into the schedule."""
    if crash_count_in_window <= 0:
        return _BACKOFF_SCHEDULE[0]
    idx = min(crash_count_in_window - 1, len(_BACKOFF_SCHEDULE) - 1)
    return _BACKOFF_SCHEDULE[idx]


def detect_color_support(stream: object | None = None) -> bool:
    """Decide whether to emit ANSI color codes. Defaults to stdout.

    True only when the stream looks like a real terminal (isatty)
    AND the user hasn't set NO_COLOR. Pure (modulo the env read);
    no terminal mutations.
    """
    if os.environ.get("NO_COLOR"):
        return False
    if stream is None:
        stream = sys.stdout
    try:
        return bool(getattr(stream, "isatty", lambda: False)())
    except Exception:  # noqa: BLE001
        return False


# ──────────────────────────────────────────────────────────────────
# Child spec — runtime state for one process kind
# ──────────────────────────────────────────────────────────────────


@dataclass
class ChildSpec:
    """Runtime state for one supervised child (web/worker/scheduler).

    Owned by the multiplexer; each instance tracks its subprocess,
    reader threads, crash history, and respawn budget.
    """

    kind: str
    host: str
    port: int
    crashes: deque[float] = field(default_factory=deque)
    # Deliberate self-restarts (rc == RESTART_EXIT_CODE) — separate ledger so
    # a self-update restart never burns the crash budget, while a restart
    # LOOP still breaks via _RESTART_MAX_IN_WINDOW.
    restarts: deque[float] = field(default_factory=deque)
    proc: subprocess.Popen | None = None
    boot_count: int = 0
    # Live-port probe state, reset on every spawn (see _check_port_alive).
    port_seen_open: bool = False
    port_refusals: int = 0
    next_port_probe: float = 0.0
    # Reader threads (one per stdout, one per stderr). Daemon threads
    # — they exit when the main thread exits.
    _stdout_thread: threading.Thread | None = field(default=None, repr=False)
    _stderr_thread: threading.Thread | None = field(default=None, repr=False)
    # Optional structured event recorder (e.g. supervisor.log writer).
    # The orchestrator wires this in.
    _event_recorder: Callable[[dict], None] | None = field(default=None, repr=False)


def build_child_command(kind: str, host: str, port: int) -> list[str]:
    """Build the subprocess argv for one child.

    Routes through ``agntspace web/worker/scheduler --no-supervise``
    so the child doesn't try to start its OWN supervisor (which would
    be nested under us, defeating the multiplexer's whole point).

    Pure — no subprocess spawn, just argv construction.
    """
    if kind not in _MULTIPLEXED_KINDS:
        raise ValueError(
            f"Unknown multiplexer kind {kind!r}; "
            f"expected one of {_MULTIPLEXED_KINDS}",
        )
    return [
        sys.executable, "-m", "agntspace", kind,
        "--host", host, "--port", str(port),
        "--no-supervise",
    ]


# ──────────────────────────────────────────────────────────────────
# Multiplexer orchestrator
# ──────────────────────────────────────────────────────────────────


class Multiplexer:
    """Runs web + worker + scheduler as a single supervised group.

    Thread model:
      - 1 main thread (the caller — runs the `run()` loop)
      - 3 children, each spawned as a Popen subprocess
      - 6 reader threads (stdout + stderr per child) that forward
        lines into a shared output queue
      - 1 drain thread that consumes the output queue and prints
        lines in arrival order to the terminal

    Lifecycle (service semantics, 2026-07-13):
      - `run()` spawns all 3, starts reader threads, then enters
        a poll loop watching for child exits
      - EVERY child exit is respawned: rc==RESTART_EXIT_CODE
        (deliberate self-restart) immediately + budget-free;
        rc==0 (the silent-startup-failure class — uvicorn exits 0
        on a failed port bind) and crashes under the shared crash
        budget with backoff. The group runs until stopped.
      - On KeyboardInterrupt, sends SIGTERM (POSIX) / taskkill
        (Windows) to each child, waits up to 10s, hard-kills any
        survivor
      - On crash-loop (or restart-loop) break for any child,
        terminates the whole group and exits 1
    """

    def __init__(
        self,
        host: str,
        web_port: int,
        worker_port: int,
        scheduler_port: int,
        *,
        use_color: bool | None = None,
        event_recorder: Callable[[dict], None] | None = None,
        output_stream: IO[str] | None = None,
    ) -> None:
        self._children = [
            ChildSpec(kind="web", host=host, port=web_port),
            ChildSpec(kind="worker", host=host, port=worker_port),
            ChildSpec(kind="scheduler", host=host, port=scheduler_port),
        ]
        self._use_color = (
            detect_color_support() if use_color is None else use_color
        )
        self._event_recorder = event_recorder or (lambda _e: None)
        self._output_stream = output_stream or sys.stdout
        self._output_queue: queue.Queue[str] = queue.Queue()
        self._shutdown_requested = threading.Event()
        self._drain_thread: threading.Thread | None = None

        for child in self._children:
            child._event_recorder = self._event_recorder

    # ── Public API ───────────────────────────────────────────────

    def run(self) -> int:
        """Run the multiplexer until stopped or a child exit-loops.

        Returns the exit code: 1 if any crash/restart-loop broke (or a
        spawn failed), 130 if interrupted by Ctrl-C. Service children
        are always respawned, so there is no "all done" exit.
        """
        self._event_recorder({
            "kind": "multiplexer_start",
            "pid": os.getpid(),
            "children": [c.kind for c in self._children],
        })

        # Start drain thread first so reader threads have somewhere
        # to send output before any child spawns.
        self._drain_thread = threading.Thread(
            target=self._drain_loop,
            name="multiplexer-drain",
            daemon=True,
        )
        self._drain_thread.start()

        # Spawn all three children. Spawn failures are fatal —
        # we won't try to limp along with 2 of 3 working.
        for child in self._children:
            if not self._spawn_child(child):
                self._shutdown_all()
                return 1

        try:
            return self._supervise_loop()
        except KeyboardInterrupt:
            self._event_recorder({"kind": "multiplexer_interrupted"})
            self._shutdown_all()
            return 130

    # ── Spawn / read / drain ─────────────────────────────────────

    def _spawn_child(self, child: ChildSpec) -> bool:
        """Spawn one child + start its reader threads. Returns True
        on success, False if Popen failed."""
        cmd = build_child_command(child.kind, child.host, child.port)
        env = dict(os.environ)
        # Force unbuffered stdout in the child so output appears
        # immediately. Without this, Python's stdout block-buffers
        # when redirected to a pipe and lines pile up until full.
        env["PYTHONUNBUFFERED"] = "1"
        # Make sure the child knows it's running under the
        # multiplexer (debugging hint; not currently consulted).
        env["AGNTSPACE_MULTIPLEXED"] = "1"

        try:
            child.proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL,
                env=env,
                bufsize=1,  # line-buffered (mostly advisory; PYTHONUNBUFFERED does the real work)
                # Decode bytes → str at the boundary so the reader
                # threads can split on newlines cleanly.
                encoding="utf-8",
                errors="replace",
            )
        except Exception as exc:  # noqa: BLE001
            self._enqueue(child.kind, f"FAILED TO SPAWN: {exc}", is_error=True)
            self._event_recorder({
                "kind": "multiplexer_spawn_failed",
                "child_kind": child.kind,
                "error": str(exc)[:500],
            })
            return False

        child.boot_count += 1
        child.port_seen_open = False
        child.port_refusals = 0
        child.next_port_probe = 0.0
        self._event_recorder({
            "kind": "multiplexer_child_spawned",
            "child_kind": child.kind,
            "child_pid": child.proc.pid,
            "boot_count": child.boot_count,
        })

        # Reader threads. Each blocks on .readline() and forwards.
        child._stdout_thread = threading.Thread(
            target=self._read_stream,
            args=(child, child.proc.stdout, False),
            name=f"multiplexer-{child.kind}-stdout",
            daemon=True,
        )
        child._stderr_thread = threading.Thread(
            target=self._read_stream,
            args=(child, child.proc.stderr, True),
            name=f"multiplexer-{child.kind}-stderr",
            daemon=True,
        )
        child._stdout_thread.start()
        child._stderr_thread.start()
        return True

    def _read_stream(
        self, child: ChildSpec, stream: IO[str] | None, is_error: bool,
    ) -> None:
        """Reader thread body. Loops readline() → enqueue until EOF.

        Catches every exception so a broken stream never crashes the
        thread without notice; the multiplexer's main loop will
        eventually see the child exited and handle respawn.
        """
        if stream is None:
            return
        try:
            for line in iter(stream.readline, ""):
                if not line:
                    break
                # Strip the trailing newline; the drain adds one.
                self._enqueue(child.kind, line.rstrip("\r\n"), is_error=is_error)
        except Exception as exc:  # noqa: BLE001
            self._enqueue(
                child.kind,
                f"READER THREAD ERROR: {exc}",
                is_error=True,
            )

    def _enqueue(self, kind: str, line: str, *, is_error: bool = False) -> None:
        """Format + enqueue one line for the drain thread to print."""
        formatted = format_prefixed_line(kind, line, use_color=self._use_color)
        if is_error and self._use_color:
            # Tint the whole line red on stderr lines.
            formatted = f"\x1b[31m{formatted}\x1b[0m"
        self._output_queue.put(formatted)

    def _drain_loop(self) -> None:
        """Single-threaded printer. Consumes the output queue and
        writes lines to the configured stream so two children
        writing simultaneously don't interleave."""
        while not self._shutdown_requested.is_set() or not self._output_queue.empty():
            try:
                line = self._output_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                self._output_stream.write(line + "\n")
                self._output_stream.flush()
            except Exception:  # noqa: BLE001
                # Stream broken (terminal closed?) — drop the line
                # rather than crashing the multiplexer.
                pass

    # ── Supervise loop ───────────────────────────────────────────

    def _supervise_loop(self) -> int:
        """Watch all children forever; the group runs until stopped.

        Polls each child's `Popen.poll()` non-blockingly every 100ms.
        Service semantics (2026-07-13 silent-missing-scheduler fix): EVERY
        child exit is respawned —

        * rc == RESTART_EXIT_CODE: a deliberate self-restart (self-update /
          setup / vault move via ``infra.self_restart``) — respawn
          immediately, budget-free (own generous loop cap).
        * rc == 0: a clean exit of a SERVICE child is a failure, not "the
          role finished" — uvicorn exits 0 when its port bind fails, which
          is exactly how the scheduler went silently missing. Respawn under
          the crash budget so a clean-exit loop still breaks.
        * anything else: crash — respawn under the budget with backoff.

        Returns only on crash-loop break (1) or via KeyboardInterrupt in
        the caller (130).
        """
        while True:
            for child in self._children:
                proc = child.proc
                if proc is None:
                    continue
                rc = proc.poll()
                if rc is None:
                    self._check_port_alive(child, time.monotonic())
                    continue  # still running (or just stopped for a dead port)

                # Child exited. Drain its readers before classifying.
                self._join_readers(child, timeout=2.0)
                now = time.time()

                if rc == RESTART_EXIT_CODE:
                    # Deliberate handoff — respawn NOW, own loop cap.
                    child.restarts.append(now)
                    while child.restarts and (now - child.restarts[0]) > _CRASH_WINDOW_SECONDS:
                        child.restarts.popleft()
                    self._event_recorder({
                        "kind": "multiplexer_child_restart_requested",
                        "child_kind": child.kind,
                        "boot_count": child.boot_count,
                        "restarts_in_window": len(child.restarts),
                    })
                    if len(child.restarts) > _RESTART_MAX_IN_WINDOW:
                        self._enqueue(
                            child.kind,
                            f"restart loop ({len(child.restarts)} deliberate "
                            f"restarts in {_CRASH_WINDOW_SECONDS:.0f}s) — "
                            f"shutting down group",
                            is_error=True,
                        )
                        self._event_recorder({
                            "kind": "multiplexer_restart_loop_break",
                            "child_kind": child.kind,
                            "restarts_in_window": len(child.restarts),
                        })
                        self._shutdown_all()
                        return 1
                    if not self._restart_group(child, rc):
                        self._shutdown_all()
                        return 1
                    continue

                # Clean exit OR crash — both respawn under the crash budget.
                child.crashes.append(now)
                if not should_respawn(child.crashes, now=now):
                    # Exit-loop break for THIS child → shut down the
                    # whole group.
                    self._event_recorder({
                        "kind": "multiplexer_crash_loop_break",
                        "child_kind": child.kind,
                        "rc": rc,
                        "crashes_in_window": len(child.crashes),
                    })
                    self._enqueue(
                        child.kind,
                        f"crash-loop break ({len(child.crashes)} exits in "
                        f"{_CRASH_WINDOW_SECONDS:.0f}s) — shutting down group",
                        is_error=True,
                    )
                    self._shutdown_all()
                    return 1

                backoff = backoff_seconds(len(child.crashes))
                if rc == 0:
                    # The silent-startup-failure class: uvicorn's failed
                    # bind exits 0. Visible + respawned, never "done".
                    self._event_recorder({
                        "kind": "multiplexer_child_clean_exit",
                        "child_kind": child.kind,
                        "boot_count": child.boot_count,
                        "exits_in_window": len(child.crashes),
                        "backoff_seconds": backoff,
                        "respawning": True,
                    })
                    self._enqueue(
                        child.kind,
                        f"exited cleanly (rc=0) — service children are "
                        f"always respawned (exit {len(child.crashes)} of "
                        f"{_CRASH_MAX_IN_WINDOW} budget). Respawning in "
                        f"{backoff}s...",
                        is_error=True,
                    )
                else:
                    self._event_recorder({
                        "kind": "multiplexer_child_crashed",
                        "child_kind": child.kind,
                        "rc": rc,
                        "crashes_in_window": len(child.crashes),
                        "backoff_seconds": backoff,
                    })
                    self._enqueue(
                        child.kind,
                        f"crashed rc={rc} (crash {len(child.crashes)} of "
                        f"{_CRASH_MAX_IN_WINDOW}). Respawning in {backoff}s...",
                        is_error=True,
                    )
                # Sleep in small increments so Ctrl-C lands fast.
                deadline = time.time() + backoff
                while time.time() < deadline:
                    if self._shutdown_requested.is_set():
                        return 1
                    time.sleep(0.1)
                # The launcher's exit is not the server's exit (see
                # _terminate_tree): a launcher that died under its server
                # leaves an ORPHAN holding the port, and a respawn into it
                # dies at bind — the same half-stack the deliberate restart
                # already refuses. Prove the port is free first; never kill
                # by port (the 2026-04-25 decision), name the holders and
                # stop, so the outside supervisor sees a failure rather than
                # an unsupervised server running beside a crash loop.
                held = self._port_still_held(child)
                if held is not None:
                    self._enqueue(
                        child.kind,
                        f"port {held['port']} is still held by pid(s) {held['pids']} "
                        f"after the launcher exited — an orphaned server; respawn "
                        f"called off, shutting down group",
                        is_error=True,
                    )
                    self._shutdown_all()
                    return 1
                if not self._spawn_child(child):
                    self._shutdown_all()
                    return 1

            # 100ms poll cadence — fast enough to catch Ctrl-C; slow
            # enough to keep CPU near-zero.
            time.sleep(0.1)

    def _check_port_alive(self, child: ChildSpec, now: float) -> bool:
        """Stop a RUNNING child whose port has stopped answering.

        Probes every ``_PORT_PROBE_INTERVAL_SECONDS``. Until the port has
        answered once in this boot nothing is judged (the child is still
        starting). After that, ``_PORT_REFUSALS_BEFORE_RESTART`` refusals in a
        row record ``multiplexer_child_port_dead`` and stop the child's tree;
        the supervise loop then sees an exit and respawns it under the
        crash budget, the same path any crash takes. Returns True when it
        stopped the child. Test doubles (no real process) are never probed.
        """
        proc = child.proc
        if not _is_real_process(proc) or now < child.next_port_probe:
            return False
        child.next_port_probe = now + _PORT_PROBE_INTERVAL_SECONDS
        if not port_is_free(child.host, child.port):
            child.port_seen_open = True
            child.port_refusals = 0
            return False
        if not child.port_seen_open:
            return False
        child.port_refusals += 1
        if child.port_refusals < _PORT_REFUSALS_BEFORE_RESTART:
            return False
        self._event_recorder({
            "kind": "multiplexer_child_port_dead",
            "child_kind": child.kind,
            "port": child.port,
            "child_pid": proc.pid,
            "refusals": child.port_refusals,
        })
        self._enqueue(
            child.kind,
            f"port {child.port} has refused connections for {child.port_refusals} "
            f"checks while the process is alive — stopping it so it is respawned",
            is_error=True,
        )
        child.port_refusals = 0
        _terminate_tree(proc)
        return True

    # ── Shutdown ─────────────────────────────────────────────────

    def _restart_group(self, trigger: ChildSpec, rc: int) -> bool:
        """A deliberate restart is STACK-WIDE (remote-node N2, 2026-09-08).
        A vault staged by a move needs every database closed before the
        swap; a self-update needs every child on the new code; a completed
        setup needs every child on the new vault — respawning only the
        child that asked left the other two on the old vault / code. Stop
        the others (their whole TREE), prove every port is free, run the
        between-boots hook with nothing alive, respawn all three. Returns
        False when a port stayed held or a spawn failed — the loop then
        shuts the group down and exits 1, so the outside supervisor sees
        a failure instead of a crash-looping half stack."""
        self._enqueue(trigger.kind, f"restart requested (rc={rc}) — restarting the whole group")
        self._event_recorder({"kind": "multiplexer_group_restart", "trigger": trigger.kind})
        held = self._stop_children([c for c in self._children if c is not trigger])
        trigger_held = self._port_still_held(trigger)
        if trigger_held is not None:
            held.append(trigger_held)
        if held:
            # Never a kill by port (the 2026-04-25 decision in cli._try_reclaim_port):
            # name the holders and stop, rather than respawn into a bind failure.
            for h in held:
                self._enqueue(h["child_kind"], f"port {h['port']} is still held by pid(s) {h['pids']} — restart called off", is_error=True)
            return False
        try:
            applied = _between_boots()
        except Exception as exc:  # noqa: BLE001 — the hook never blocks a respawn
            applied = {"applied": False, "reason": str(exc)}
        applied = applied or {"applied": False, "reason": "nothing pending"}
        self._event_recorder({"kind": "multiplexer_between_boots", **{k: str(v) for k, v in applied.items() if k != "manifest"}})
        if applied.get("applied"):
            self._enqueue(trigger.kind, f"vault import applied: {applied.get('root_dir')} is the vault now")
        # all() short-circuits: the first failed spawn stops the respawn.
        return all(self._spawn_child(child) for child in self._children)

    def _port_still_held(self, child: ChildSpec) -> dict | None:
        """The ONE port proof for a child whose launcher has exited — the
        deliberate restart's trigger and the crash respawn share it. Waits
        up to ``_PORT_RELEASE_SECONDS`` for the port to refuse connections;
        when it is still accepting, records ``multiplexer_port_still_held``
        with the holders' pids and returns that entry. ``None`` when the
        port is free, or when the child is a test double (no tree, no port
        to prove)."""
        if not _is_real_process(child.proc):
            return None
        if wait_port_free(child.host, child.port, timeout=_PORT_RELEASE_SECONDS):
            return None
        entry = {"child_kind": child.kind, "port": child.port, "pids": pids_listening_on(child.port)}
        self._event_recorder({"kind": "multiplexer_port_still_held", **entry})
        return entry

    def _stop_children(self, children: list[ChildSpec]) -> list[dict]:
        """Stop the given children — their whole trees — graceful then hard,
        join their readers, then WAIT for each real child's port to be free
        (a launcher's exit is not the server's exit). Returns the ports still
        held at the deadline, each with the holders' pids, as an event and a
        list; never kills by port. Runs without the group-shutdown flag so
        the supervise loop keeps going afterwards."""
        real = [c for c in children if _is_real_process(c.proc)]
        for child in children:
            proc = child.proc
            if proc is None or proc.poll() is not None:
                continue
            _terminate_tree(proc)
        deadline = time.time() + _GRACEFUL_SHUTDOWN_SECONDS
        for child in children:
            proc = child.proc
            if proc is None:
                continue
            try:
                proc.wait(timeout=max(0.0, deadline - time.time()))
            except subprocess.TimeoutExpired:
                pass
        for child in children:
            proc = child.proc
            if proc is None or proc.poll() is not None:
                continue
            try:
                proc.kill()
                proc.wait(timeout=_HARD_KILL_GRACE_SECONDS)
            except Exception:  # noqa: BLE001
                pass
        for child in children:
            self._join_readers(child, timeout=1.0)
            child.proc = None
        held: list[dict] = []
        for child in real:
            if wait_port_free(child.host, child.port, timeout=_PORT_RELEASE_SECONDS):
                continue
            entry = {"child_kind": child.kind, "port": child.port, "pids": pids_listening_on(child.port)}
            held.append(entry)
            self._event_recorder({"kind": "multiplexer_port_still_held", **entry})
        return held

    def _shutdown_all(self) -> None:
        """Send graceful shutdown to all children, escalate to hard
        kill after the configured grace period. Idempotent."""
        if self._shutdown_requested.is_set():
            return
        self._shutdown_requested.set()
        self._event_recorder({"kind": "multiplexer_shutdown_started"})

        # The same stop as a group restart: the whole tree, then the port
        # proof — a crash-loop break used to leave the servers under the
        # launchers alive and holding their ports (measured 2026-09-08).
        self._stop_children(list(self._children))

        # Final drain pass.
        for child in self._children:
            self._join_readers(child, timeout=1.0)

        if self._drain_thread is not None:
            self._drain_thread.join(timeout=2.0)

        self._event_recorder({"kind": "multiplexer_shutdown_complete"})

    def _join_readers(self, child: ChildSpec, *, timeout: float) -> None:
        """Wait briefly for both reader threads of one child to drain.

        Bounded — a stuck reader thread shouldn't block shutdown
        forever. Daemon threads will die with the process if they
        don't return.
        """
        per_thread_timeout = max(0.1, timeout / 2.0)
        for thread in (child._stdout_thread, child._stderr_thread):
            if thread is None or not thread.is_alive():
                continue
            try:
                thread.join(timeout=per_thread_timeout)
            except Exception:  # noqa: BLE001
                pass
