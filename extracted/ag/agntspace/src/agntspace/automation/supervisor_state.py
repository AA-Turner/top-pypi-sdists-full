"""Attribution for how the PREVIOUS supervisor tree died.

Closes the diagnostic gap found 2026-07-15 (chip task_2b4ce684). A session
filed "the multiplexed tree dies as a whole with NO child_exit/shutdown
events, then a fresh supervisor starts minutes later". Investigated: every
occurrence was our own ``scripts/restart-stack.ps1`` doing
``taskkill /F /IM pythonw.exe`` — and supervisor + all three children are
pythonw, so one command terminates the whole tree.

The load-bearing insight:

    A ``taskkill /F`` victim CANNOT log its own death. ``TerminateProcess``
    runs no atexit, no finally, no signal handler. "Every tree death should
    leave an event" is unachievable FROM THE DYING PROCESS by construction.

So this module does not try. It infers the prior death on the NEXT boot:

- The live supervisor heartbeats ``supervisor-state.json`` every
  ``HEARTBEAT_INTERVAL`` seconds and stamps ``clean_shutdown: true`` when it
  exits through a code path that logged its own reason.
- The next boot reads that file BEFORE overwriting it. A missing
  ``clean_shutdown`` means the prior tree was killed mid-flight, and
  ``last_beat_ts`` dates the death to within one heartbeat interval.
- An intentional stop drops a ``restart-intent.json`` breadcrumb first, so
  the boot can separate ``operator_restart`` (expected, boring) from
  ``unexplained`` (a REAL anomaly worth investigating).

Why a separate file instead of the process lock, which already heartbeats and
already reports ``stale_reclaimed``: ``cli stop`` calls
``_cleanup_supervisor_locks()``, which unlinks every ``.lock-*`` file. The
lock is destroyed as evidence on exactly the path we most need to classify —
which is why supervisor.log shows ``reason: "fresh"`` for every restart
instead of the ``stale_reclaimed`` you'd expect after a hard kill. This file
lives in ``log_dir`` next to supervisor.log and no stop path touches it.

Design choices:

- **The classifier is PURE.** ``classify_prior_exit()`` takes dicts + ``now``
  and returns a verdict — no clock, no filesystem. The whole decision matrix
  is tested without spawning a process or killing anything.
- **Writes are atomic (tmp + os.replace).** The thing we are defending
  against is being terminated at an arbitrary instruction, which includes
  mid-write. A torn state file would misclassify the next boot — the exact
  failure this module exists to prevent.
- **Never raises.** Diagnostics must never be the reason supervision breaks.
  Every public entry point swallows and degrades to "unknown".
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# arch:deterministic — diagnostic cadence, not strategy. 5s bounds the
# death-time estimate to +/-5s (the useful property: "died at 18:41:02 +/-5s"
# is diagnosable, "died sometime in the last 4 minutes" is not). The write is
# a few hundred bytes to the same page every 5s — negligible next to the
# three uvicorn children this supervises.
HEARTBEAT_INTERVAL: float = 5.0

# arch:deterministic — how long an intent breadcrumb stays valid. An
# intentional stop kills the tree within seconds; restart-stack.ps1's own
# port-free wait is bounded at 60s. 180s covers a slow graceful stop with
# generous margin while staying far too short to excuse an unrelated crash
# hours later. The breadcrumb is ALSO consumed (deleted) on the next boot, so
# this window is the second line of defense, not the only one.
INTENT_WINDOW_SECONDS: float = 180.0

STATE_FILENAME: str = "supervisor-state.json"
INTENT_FILENAME: str = "restart-intent.json"

# Verdict kinds. Closed enum — a sixth kind means a deliberate code change
# here plus a new branch in the classifier.
VERDICT_FIRST_BOOT: str = "first_boot"
VERDICT_CLEAN: str = "clean"
VERDICT_CRASHED: str = "crashed"
VERDICT_OPERATOR_RESTART: str = "operator_restart"
VERDICT_UNEXPLAINED: str = "unexplained"


@dataclass(frozen=True)
class ExitVerdict:
    """How the previous supervisor tree ended. Pure data.

    ``death_ts_estimate`` is the prior supervisor's last heartbeat — the last
    moment it is PROVEN to have been alive. The true death is somewhere in
    ``[death_ts_estimate, death_ts_estimate + death_uncertainty_seconds]``.
    """

    kind: str
    prior_pid: int | None = None
    prior_boot_ts: float | None = None
    death_ts_estimate: float | None = None
    death_uncertainty_seconds: float | None = None
    downtime_seconds: float | None = None
    prior_uptime_seconds: float | None = None
    intent_reason: str = ""
    intent_source: str = ""
    exit_error: str = ""
    detail: str = ""

    @property
    def is_anomaly(self) -> bool:
        """True only for a death nothing accounts for.

        This is the whole point of the module: ``operator_restart`` is the
        boring 99% case that generated a false bug report, and it must NOT
        read as an anomaly.
        """
        return self.kind == VERDICT_UNEXPLAINED

    def to_event(self) -> dict[str, Any]:
        """Render as a supervisor.log event payload."""
        event: dict[str, Any] = {
            "kind": "supervisor_prior_exit",
            "verdict": self.kind,
            "anomaly": self.is_anomaly,
        }
        for key in (
            "prior_pid", "prior_boot_ts", "death_ts_estimate",
            "death_uncertainty_seconds", "downtime_seconds",
            "prior_uptime_seconds", "intent_reason", "intent_source",
            "exit_error", "detail",
        ):
            value = getattr(self, key)
            if value not in (None, ""):
                event[key] = value
        return event


# ──────────────────────────────────────────────────────────────────
# Pure classifier — the whole decision matrix, no I/O
# ──────────────────────────────────────────────────────────────────


def classify_prior_exit(
    prior_state: dict[str, Any] | None,
    intent: dict[str, Any] | None,
    *,
    now: float,
    heartbeat_interval: float = HEARTBEAT_INTERVAL,
    intent_window_seconds: float = INTENT_WINDOW_SECONDS,
) -> ExitVerdict:
    """Decide how the previous supervisor died. Pure — no clock, no FS.

    ``prior_state`` is the parsed previous ``supervisor-state.json`` (None if
    absent/corrupt). ``intent`` is the parsed ``restart-intent.json`` (None if
    absent). ``now`` is the current boot time.

    The matrix:

    =================================  ==================
    prior state                        verdict
    =================================  ==================
    absent / unparseable               first_boot
    clean_shutdown: true               clean
    exit_error stamped                 crashed
    unclean + intent in window         operator_restart
    unclean + no intent                unexplained
    =================================  ==================

    Only ``unexplained`` is an anomaly. A hard kill by our own restart script
    is expected and must classify as ``operator_restart`` — the false-alarm
    case this module exists to eliminate.
    """
    if not prior_state or not isinstance(prior_state, dict):
        return ExitVerdict(
            kind=VERDICT_FIRST_BOOT,
            detail="no prior supervisor state on disk (first boot, or logs cleared)",
        )

    prior_pid = _safe_int(prior_state.get("pid"))
    prior_boot_ts = _safe_float(prior_state.get("boot_ts"))
    last_beat = _safe_float(prior_state.get("last_beat_ts"))
    exit_error = str(prior_state.get("exit_error") or "")

    uptime: float | None = None
    if prior_boot_ts is not None and last_beat is not None and last_beat >= prior_boot_ts:
        uptime = last_beat - prior_boot_ts

    # A clean exit stamps its own timestamp; prefer it over the last beat.
    clean = bool(prior_state.get("clean_shutdown"))
    if clean:
        exit_ts = _safe_float(prior_state.get("exit_ts")) or last_beat
        rc = prior_state.get("exit_rc")
        return ExitVerdict(
            kind=VERDICT_CLEAN,
            prior_pid=prior_pid,
            prior_boot_ts=prior_boot_ts,
            death_ts_estimate=exit_ts,
            death_uncertainty_seconds=0.0,
            downtime_seconds=_gap(exit_ts, now),
            prior_uptime_seconds=uptime,
            detail=(
                f"prior supervisor exited through a logged code path (rc={rc})"
                if rc is not None
                else "prior supervisor exited through a logged code path"
            ),
        )

    # The supervisor caught its own exception on the way out. Unclean, but
    # fully accounted for — the traceback is in the event log. Not an anomaly.
    if exit_error:
        return ExitVerdict(
            kind=VERDICT_CRASHED,
            prior_pid=prior_pid,
            prior_boot_ts=prior_boot_ts,
            death_ts_estimate=_safe_float(prior_state.get("exit_ts")) or last_beat,
            death_uncertainty_seconds=0.0,
            downtime_seconds=_gap(
                _safe_float(prior_state.get("exit_ts")) or last_beat, now,
            ),
            prior_uptime_seconds=uptime,
            exit_error=exit_error[:500],
            detail="prior supervisor died of an unhandled exception (traceback in supervisor.log)",
        )

    # Unclean: terminated without running any exit code. Was it us?
    intent_reason = ""
    intent_source = ""
    intent_ts: float | None = None
    if intent and isinstance(intent, dict):
        intent_ts = _safe_float(intent.get("ts"))
        intent_reason = str(intent.get("reason") or "")
        intent_source = str(intent.get("source") or "")

    if intent_ts is not None and last_beat is not None:
        # The breadcrumb is written BEFORE the kill, so a valid intent
        # precedes the death (allow one heartbeat of slack for a beat that
        # landed just after the breadcrumb). Deaths BEFORE the breadcrumb are
        # not explained by it.
        delta = last_beat - intent_ts
        if -heartbeat_interval <= delta <= intent_window_seconds:
            return ExitVerdict(
                kind=VERDICT_OPERATOR_RESTART,
                prior_pid=prior_pid,
                prior_boot_ts=prior_boot_ts,
                death_ts_estimate=last_beat,
                death_uncertainty_seconds=heartbeat_interval,
                downtime_seconds=_gap(last_beat, now),
                prior_uptime_seconds=uptime,
                intent_reason=intent_reason,
                intent_source=intent_source,
                detail=(
                    f"hard-killed {delta:.1f}s after an intentional stop "
                    f"({intent_source or 'unknown source'}: "
                    f"{intent_reason or 'no reason given'}) — expected, not a crash"
                ),
            )

    return ExitVerdict(
        kind=VERDICT_UNEXPLAINED,
        prior_pid=prior_pid,
        prior_boot_ts=prior_boot_ts,
        death_ts_estimate=last_beat,
        death_uncertainty_seconds=heartbeat_interval if last_beat is not None else None,
        downtime_seconds=_gap(last_beat, now),
        prior_uptime_seconds=uptime,
        detail=(
            "prior supervisor tree died without running any exit code and "
            "NO intentional stop was recorded — external kill, OOM, or host "
            "power loss. THIS is the case worth investigating."
        ),
    )


def _gap(earlier: float | None, now: float) -> float | None:
    """Non-negative elapsed seconds, or None when unknowable."""
    if earlier is None:
        return None
    delta = now - earlier
    return delta if delta >= 0 else 0.0


def _safe_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _safe_float(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if result == result else None  # reject NaN


# ──────────────────────────────────────────────────────────────────
# State file — atomic I/O around the pure classifier
# ──────────────────────────────────────────────────────────────────


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write JSON so a mid-write kill can never leave a torn file.

    ``os.replace`` is atomic on both POSIX and Windows (MoveFileEx with
    REPLACE_EXISTING). Without this, being terminated between ``open`` and
    ``write`` — which is precisely the scenario this module is built for —
    would leave a truncated file that parses as "no prior state" and silently
    downgrades a real anomaly to ``first_boot``.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, default=str)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _read_json(path: Path) -> dict[str, Any] | None:
    """Parse a JSON file. Returns None on absent/corrupt/non-dict.

    utf-8-sig, not utf-8: the intent breadcrumb can be written by external
    tooling (restart-stack.ps1 under Windows PowerShell 5.1, whose
    ``Set-Content -Encoding utf8`` emits a BOM), and a strict utf-8 read
    rejects the BOM — silently voiding the intent and misclassifying every
    script-driven restart as ``unexplained``. utf-8-sig reads both forms.
    """
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


class SupervisorState:
    """Tracks the live supervisor's liveness and classifies the prior one.

    Lifecycle::

        state = SupervisorState(log_dir)
        verdict = state.classify_and_consume_prior()   # BEFORE begin()
        state.begin(children=["web", "worker", "scheduler"])
        state.start_heartbeat()                        # daemon thread
        ...
        state.mark_clean(rc=0)                         # or mark_crashed(exc)

    ``classify_and_consume_prior`` MUST be called before ``begin`` — begin
    overwrites the very file the verdict is read from.
    """

    def __init__(
        self,
        log_dir: Path,
        *,
        heartbeat_interval: float = HEARTBEAT_INTERVAL,
        clock: Any = time.time,
    ) -> None:
        self._log_dir = Path(log_dir)
        self._state_path = self._log_dir / STATE_FILENAME
        self._intent_path = self._log_dir / INTENT_FILENAME
        self._heartbeat_interval = heartbeat_interval
        self._clock = clock
        self._boot_ts: float = 0.0
        self._children: list[str] = []
        self._stop_beating = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def state_path(self) -> Path:
        return self._state_path

    @property
    def intent_path(self) -> Path:
        return self._intent_path

    # ── Boot-time classification ─────────────────────────────────

    def classify_and_consume_prior(self) -> ExitVerdict:
        """Read + classify the prior supervisor's exit, then eat the intent.

        The breadcrumb is DELETED after classification so a stop recorded now
        can never excuse an unexplained death later. Never raises — a broken
        classifier must not stop the stack from booting.
        """
        try:
            prior = _read_json(self._state_path)
            intent = _read_json(self._intent_path)
            verdict = classify_prior_exit(
                prior, intent,
                now=self._clock(),
                heartbeat_interval=self._heartbeat_interval,
            )
        except Exception as exc:  # noqa: BLE001 — diagnostics never block boot
            return ExitVerdict(
                kind=VERDICT_FIRST_BOOT,
                detail=f"prior-exit classification failed: {exc}",
            )
        finally:
            # Consume the breadcrumb regardless of the verdict.
            try:
                self._intent_path.unlink()
            except (FileNotFoundError, OSError):
                pass
        return verdict

    # ── Live tracking ────────────────────────────────────────────

    def begin(self, *, children: list[str] | None = None) -> None:
        """Stamp a fresh unclean state. Call AFTER classify_and_consume_prior."""
        self._boot_ts = self._clock()
        self._children = list(children or [])
        self._sweep_stale_temps()
        self._write(clean=False)

    def _sweep_stale_temps(self) -> None:
        """Drop temp files orphaned by a kill mid-``_atomic_write_json``.

        The window is ~1ms per 5s beat, so leaks are rare — but this module
        exists BECAUSE the process gets terminated at arbitrary instructions,
        and an accumulating pile of hidden files in the log dir is exactly the
        on-disk pollution Coding Rule 22 is about. Only sweeps our own prefix,
        and only files older than a minute so a concurrent writer's in-flight
        temp is never yanked. Never raises.
        """
        cutoff = self._clock() - 60.0
        for name in (STATE_FILENAME, INTENT_FILENAME):
            try:
                for stale in self._log_dir.glob(f".{name}.*.tmp"):
                    try:
                        if stale.stat().st_mtime < cutoff:
                            stale.unlink()
                    except OSError:
                        continue
            except OSError:
                continue

    def beat(self) -> None:
        """Refresh ``last_beat_ts``. Never raises."""
        self._write(clean=False)

    def mark_clean(self, *, rc: int | None = None) -> None:
        """Stamp a clean shutdown — the supervisor exited through a logged path."""
        self._write(clean=True, exit_rc=rc)

    def mark_crashed(self, error: str) -> None:
        """Stamp an unhandled-exception exit. Unclean, but accounted for."""
        self._write(clean=False, exit_error=str(error)[:500])

    def start_heartbeat(self) -> None:
        """Start the daemon heartbeat thread. Idempotent."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._beat_loop, name="supervisor-state-hb", daemon=True,
        )
        self._thread.start()

    def stop_heartbeat(self) -> None:
        self._stop_beating.set()

    def _beat_loop(self) -> None:
        while not self._stop_beating.wait(self._heartbeat_interval):
            self.beat()

    def _write(
        self,
        *,
        clean: bool,
        exit_rc: int | None = None,
        exit_error: str = "",
    ) -> None:
        now = self._clock()
        payload: dict[str, Any] = {
            "pid": os.getpid(),
            "boot_ts": self._boot_ts or now,
            "last_beat_ts": now,
            "children": self._children,
            "clean_shutdown": clean,
            "heartbeat_interval": self._heartbeat_interval,
        }
        if clean or exit_error:
            payload["exit_ts"] = now
        if exit_rc is not None:
            payload["exit_rc"] = exit_rc
        if exit_error:
            payload["exit_error"] = exit_error
        try:
            _atomic_write_json(self._state_path, payload)
        except Exception:  # noqa: BLE001 — state tracking never breaks supervision
            pass


# ──────────────────────────────────────────────────────────────────
# Intent breadcrumb — written by anything that kills the tree on purpose
# ──────────────────────────────────────────────────────────────────


def record_restart_intent(
    log_dir: Path,
    *,
    reason: str,
    source: str,
    clock: Any = time.time,
) -> None:
    """Declare an intentional stop BEFORE killing the tree.

    Every deliberate kill path must call this first: ``cli stop`` (which
    ``cli restart`` and ``restart-stack.ps1`` both route through) and the
    restart script's own belt-and-braces taskkill. Without the breadcrumb the
    next boot correctly reports ``unexplained`` — which is the honest answer
    when nothing declared intent, and exactly why the write must precede the
    kill rather than follow it.

    Never raises — failing to record intent degrades to a false anomaly
    report, which is noisy but safe. Failing to STOP would not be.
    """
    try:
        _atomic_write_json(
            Path(log_dir) / INTENT_FILENAME,
            {"ts": clock(), "reason": reason, "source": source, "pid": os.getpid()},
        )
    except Exception:  # noqa: BLE001 — never block a stop on diagnostics
        pass
