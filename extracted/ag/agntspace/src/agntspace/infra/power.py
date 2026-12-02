"""Always-on hardening — keep-awake + gap detection (bots B6 half 1, 2026-09-07).

The honest promise, stated once: **while an agent is working, this computer
does not doze off; when it was asleep or off, the agent knows.** Nothing here
can keep a closed lid awake — on Windows 11 ``SetThreadExecutionState`` with
``ES_SYSTEM_REQUIRED`` prevents IDLE sleep and Modern Standby still honours
the lid action; ``caffeinate -i`` and ``systemd-inhibit --what=idle:sleep``
are the same promise on macOS and Linux. Design note
``tasks/plan-b6-always-on.md`` (D1–D3).

Two engines:

* :class:`KeepAwake` — a HOLD computed from live registries. Each process
  registers the sources it owns (the web process its screens and open
  windows, the scheduler its in-flight cron runs, the worker its running
  jobs, any of them its running commands); a tick sums the counts and
  applies or clears the OS request on the transition. No leases with TTLs
  (a stale lease keeps a laptop awake for nothing), no cross-process owner
  (the OS keeps the machine awake while ANY process holds a request, which
  is the semantics we want — and the Windows call is per thread, so it has
  to live where the work lives anyway).
* :class:`GapDetector` — suspend/resume by the WALL clock: a loop that
  planned to sleep N seconds and woke far later was asleep, frozen or the
  machine was off; a durable tick stamp gives the same answer at boot.
  Whether ``time.monotonic()`` advances through S3 differs by platform and
  Python version; the wall clock plus the planned sleep is the same test
  everywhere.

Backends are three explicit ``sys.platform`` branches, each a no-op
elsewhere (the ``process_flags.py`` shape). ``ES_DISPLAY_REQUIRED`` is never
set — the screen may sleep; only the system stays awake.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import queue
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = [
    "ES_CONTINUOUS", "ES_SYSTEM_REQUIRED", "Gap", "GapDetector", "KeepAwake", "backend_name", "make_backend",
]

# winbase.h execution-state flags. arch:deterministic — OS constants, not policy.
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001

_DEFAULT_REASON = "AgntSpace: an agent is working"


# ── backends ──────────────────────────────────────────────────────────
class _Backend:
    name = "none"
    reason = ""

    def acquire(self, why: str) -> bool:  # pragma: no cover — interface
        return False

    def release(self) -> None:  # pragma: no cover — interface
        return None

    @property
    def held(self) -> bool:  # pragma: no cover — interface
        return False


class _NoneBackend(_Backend):
    """No power request is possible here; the engine still reports its state."""

    def __init__(self, reason: str) -> None:
        self.reason = reason

    def acquire(self, why: str) -> bool:
        return False

    def release(self) -> None:
        return None

    @property
    def held(self) -> bool:
        return False


class _WindowsBackend(_Backend):
    """``SetThreadExecutionState`` — scoped to the CALLING THREAD, so one
    dedicated daemon thread owns the request for the process's whole life and
    acquire/release are commands posted to it."""

    name = "windows"

    def __init__(self) -> None:
        self._cmds: queue.Queue[tuple[str, threading.Event, list[int]] | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._held = False

    def _run(self) -> None:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.SetThreadExecutionState.restype = ctypes.c_uint
        while True:
            item = self._cmds.get()
            if item is None:
                with contextlib.suppress(Exception):
                    kernel32.SetThreadExecutionState(ES_CONTINUOUS)
                return
            cmd, done, out = item
            flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED if cmd == "acquire" else ES_CONTINUOUS
            try:
                out.append(int(kernel32.SetThreadExecutionState(flags)))
            except Exception:  # noqa: BLE001
                out.append(0)
            done.set()

    def _post(self, cmd: str) -> int:
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._run, name="agntspace-keep-awake", daemon=True)
            self._thread.start()
        done = threading.Event()
        out: list[int] = []
        self._cmds.put((cmd, done, out))
        done.wait(timeout=2.0)
        return out[0] if out else 0

    def acquire(self, why: str) -> bool:
        previous = self._post("acquire")
        self._held = previous != 0  # the API returns the PREVIOUS state; 0 means the call failed
        return self._held

    def release(self) -> None:
        if self._held:
            self._post("release")
        self._held = False

    @property
    def held(self) -> bool:
        return self._held


class _ChildBackend(_Backend):
    """A child process that holds the inhibitor for as long as it lives:
    ``caffeinate -i`` on macOS, ``systemd-inhibit … sleep infinity`` on Linux."""

    def __init__(self, name: str, argv: Callable[[str], list[str]]) -> None:
        self.name = name
        self._argv = argv
        self._proc: subprocess.Popen[bytes] | None = None

    def acquire(self, why: str) -> bool:
        if self._proc is not None and self._proc.poll() is None:
            return True
        try:
            self._proc = subprocess.Popen(  # noqa: S603 — fixed argv, no shell
                self._argv(why), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                **no_window_kwargs(),
            )
        except OSError as exc:
            log.warning("keep-awake: %s could not start: %s", self.name, exc)
            self._proc = None
            return False
        return True

    def release(self) -> None:
        proc, self._proc = self._proc, None
        if proc is None:
            return
        with contextlib.suppress(Exception):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()

    @property
    def held(self) -> bool:
        return self._proc is not None and self._proc.poll() is None


def backend_name(platform: str | None = None) -> str:
    """Which backend this platform gets — the three explicit branches."""
    plat = platform or sys.platform
    if plat == "win32":
        return "windows"
    if plat == "darwin":
        return "caffeinate" if shutil.which("caffeinate") else "none"
    if plat.startswith("linux"):
        return "systemd-inhibit" if shutil.which("systemd-inhibit") else "none"
    return "none"


def make_backend(platform: str | None = None) -> _Backend:
    name = backend_name(platform)
    if name == "windows":
        return _WindowsBackend()
    if name == "caffeinate":
        return _ChildBackend("caffeinate", lambda why: ["caffeinate", "-i"])
    if name == "systemd-inhibit":
        return _ChildBackend(
            "systemd-inhibit",
            lambda why: ["systemd-inhibit", "--what=idle:sleep", "--who=AgntSpace", f"--why={why}", "--mode=block", "sleep", "infinity"],
        )
    plat = platform or sys.platform
    if plat == "darwin":
        return _NoneBackend("caffeinate is not on PATH")
    if plat.startswith("linux"):
        return _NoneBackend("systemd-inhibit is not on PATH (not a systemd system, or systemd is not installed)")
    return _NoneBackend(f"no keep-awake mechanism is known for {plat}")


# ── keep-awake engine ─────────────────────────────────────────────────
class KeepAwake:
    """Sum the registered sources; hold the OS request while any is busy."""

    def __init__(
        self,
        config: dict | None = None,
        *,
        backend: _Backend | None = None,
        enabled: bool | None = None,
        enabled_fn: Callable[[], bool] | None = None,
    ) -> None:
        cfg = dict(config or {})
        # The persistent user switch ([computer] keep_awake in config.toml) is
        # consulted on every tick, so a toggle in the web process reaches the
        # scheduler and the worker without a restart.
        self._enabled_fn = enabled_fn
        self.poll_seconds = max(1.0, float(cfg.get("poll_seconds", 5) or 5))
        self.reason = str(cfg.get("reason") or _DEFAULT_REASON)
        cfg_enabled = bool(cfg.get("enabled", True))
        self.enabled = cfg_enabled if enabled is None else bool(enabled)
        self._backend = backend or make_backend()
        self._sources: dict[str, Callable[[], int]] = {}
        self.active = False
        self.since: float | None = None
        self.last_counts: dict[str, int] = {}
        self._task: asyncio.Task[None] | None = None
        self._running = False

    def register_source(self, name: str, fn: Callable[[], int]) -> None:
        self._sources[name] = fn

    @property
    def backend(self) -> str:
        return self._backend.name

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for name, fn in self._sources.items():
            try:
                out[name] = max(0, int(fn() or 0))
            except Exception:  # noqa: BLE001
                out[name] = 0
        self.last_counts = out
        return out

    def tick(self) -> bool:
        """Apply the hold on a 0→N transition, release it on N→0. Idempotent."""
        if self._enabled_fn is not None:
            try:
                self.enabled = bool(self._enabled_fn())
            except Exception:  # noqa: BLE001
                log.debug("keep-awake: enabled source failed; keeping %s", self.enabled, exc_info=True)
        counts = self.counts()
        want = self.enabled and sum(counts.values()) > 0
        if want and not self.active:
            busy = ", ".join(f"{k}={v}" for k, v in counts.items() if v)
            ok = self._backend.acquire(self.reason)
            self.active = ok
            self.since = time.time() if ok else None
            if ok:
                log.info("keep-awake: holding (%s) via %s", busy, self._backend.name)
            elif self._backend.name != "none":
                log.warning("keep-awake: %s refused the request (%s)", self._backend.name, busy)
        elif not want and self.active:
            self._backend.release()
            self.active = False
            self.since = None
            log.info("keep-awake: released")
        return self.active

    def set_enabled(self, value: bool) -> None:
        self.enabled = bool(value)
        self.tick()

    def status(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "backend": self._backend.name,
            "backend_reason": getattr(self._backend, "reason", "") or "",
            "active": self.active,
            "since": self.since,
            "sources": dict(self.last_counts),
        }

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.get_running_loop().create_task(self._loop(), name="keep-awake")

    async def stop(self) -> None:
        self._running = False
        task, self._task = self._task, None
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        if self.active:
            with contextlib.suppress(Exception):
                self._backend.release()
            self.active = False
            self.since = None

    async def _loop(self) -> None:
        while self._running:
            try:
                self.tick()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                log.debug("keep-awake tick failed", exc_info=True)
            await asyncio.sleep(self.poll_seconds)


# ── gap detection ─────────────────────────────────────────────────────
@dataclass
class Gap:
    seconds: float
    kind: str  # "suspend" (a running loop woke late) | "off" (the process was not running)

    def to_dict(self) -> dict[str, Any]:
        return {"seconds": round(self.seconds, 1), "kind": self.kind}


class GapDetector:
    """A loop tells the detector how long it plans to sleep; when it wakes it
    asks whether far more time passed. A durable stamp gives the boot-time
    answer: how long since the last tick of the previous process."""

    def __init__(self, threshold_seconds: float = 120.0, *, stamp_path: Path | None = None, clock: Callable[[], float] = time.time) -> None:
        self.threshold_seconds = max(1.0, float(threshold_seconds))
        self._stamp_path = stamp_path
        self._clock = clock
        self._last_wake: float | None = None
        self._planned: float = 0.0
        self.last_gap: Gap | None = None

    def before_sleep(self, planned_seconds: float) -> None:
        self._last_wake = self._clock()
        self._planned = max(0.0, float(planned_seconds))
        self.write_stamp()

    def check(self) -> Gap | None:
        if self._last_wake is None:
            return None
        drift = self._clock() - (self._last_wake + self._planned)
        self._last_wake = None
        if drift > self.threshold_seconds:
            self.last_gap = Gap(seconds=drift, kind="suspend")
            return self.last_gap
        return None

    def boot_gap(self) -> Gap | None:
        """How long since the previous process last ticked — the machine was
        off (or the stack was down) for that long. Writes a fresh stamp."""
        stamp = self.read_stamp()
        self.write_stamp()
        if stamp is None:
            return None
        gap = self._clock() - stamp
        if gap > self.threshold_seconds:
            self.last_gap = Gap(seconds=gap, kind="off")
            return self.last_gap
        return None

    def read_stamp(self) -> float | None:
        if self._stamp_path is None:
            return None
        try:
            data = json.loads(self._stamp_path.read_text(encoding="utf-8"))
            return float(data.get("last_tick"))
        except (OSError, ValueError, TypeError, AttributeError):
            return None

    def write_stamp(self) -> None:
        if self._stamp_path is None:
            return
        try:
            self._stamp_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._stamp_path.with_suffix(self._stamp_path.suffix + ".tmp")
            tmp.write_text(json.dumps({"last_tick": self._clock()}), encoding="utf-8")
            tmp.replace(self._stamp_path)
        except OSError:
            log.debug("gap detector: stamp not written", exc_info=True)
