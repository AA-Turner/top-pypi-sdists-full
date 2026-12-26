"""StatusMixin, Run's methods: run.set_status and the status a sys.exit code or exception means."""

from __future__ import annotations
from typing import Any
from probe.sdk.routes import WriteOp, path_for


#: Statuses after which a run can never beat again. Mirrors the server's CHECK
#: constraint minus 'created'/'running' (db/experiment/schema.sql in research-os).
_TERMINAL_STATUSES = frozenset({"completed", "failed", "crashed", "canceled", "untracked"})


def status_for_system_exit(code: object, in_flight: BaseException | None) -> tuple[str, int]:
    """(run status, process exit status) for ``sys.exit(code)`` / ``SystemExit(code)``.

    The exit status is what the OS will report: None and False are 0, an int
    is taken modulo 256 (``sys.exit(-1)`` exits 255, ``sys.exit(256)`` exits
    0), anything else -- a message -- prints and exits 1. Never negative, so a
    stored code can never read as "killed by a signal". Ctrl-C in flight
    (Lightning's ``except KeyboardInterrupt: sys.exit(1)``) is ``canceled``."""
    exit_code = (int(code) & 0xFF) if isinstance(code, int) else (0 if code is None else 1)
    if isinstance(in_flight, KeyboardInterrupt):
        return "canceled", exit_code
    return ("completed" if exit_code == 0 else "failed"), exit_code


#: A child's exit reported as a RUN status: `probe exec`'s launcher, and a wrapper's
#: ``finish(exit_code=)``.
#:
#: SIGINT IS A DECISION, NOT A DEFECT. `fluent.py` already says so for the
#: in-process path -- it maps KeyboardInterrupt to 'canceled' -- but `execute`
#: mapped purely on "is the code zero", so Ctrl-C under `probe exec` closed the
#: run 'failed' and mailed the researcher a crash notice about a run they had
#: just stopped themselves. Both spellings: `subprocess.run` reports a signalled
#: child as -N; a shell in between reports 128+N.
#:
#: SO IS A STOP FROM ANOTHER PROCESS OF THIS USER ON THIS MACHINE (an agent's or a
#: person's `kill`). This reverses #1843's "a `kill` from another session alerts"
#: for that case only: a scheduler's preemption, an eviction, a supervisor's stop,
#: another user's kill and an out-of-memory kill still end 'failed' and alert.
#: Only a direct signal death (-N) is judged; 137/143 are ordinary exit codes a
#: shell or `docker run` in between passes on, so they stay 'failed'.
#:
#: * -15: the launcher cannot see who sent it; the child's own verdict does
#:   (``note``, from `preempt.read_exit_note`). Without one: 'failed'.
#: * -9: no sender is recorded anywhere for SIGKILL. 'canceled' only when this
#:   machine's out-of-memory counter was readable at both ends and did not move
#:   (``is_oom_unchanged``, `launch/oom.py`); a risen or unreadable one is 'failed',
#:   and so is a child that noted 'failed' before it was killed.
def _status_for_exit(
    returncode: int, *, note: str | None = None, is_oom_unchanged: bool = False
) -> str:
    import signal as _signal

    if returncode == 0:
        return "completed"
    if returncode in (-_signal.SIGINT, 128 + int(_signal.SIGINT)):
        return "canceled"
    if note == "failed":
        # The child saw a stop that alerts (its parent, the platform); a SIGKILL that followed
        # (an escalation) does not make it deliberate.
        return "failed"
    if returncode == -_signal.SIGTERM and note == "canceled":
        return "canceled"
    if returncode == -int(getattr(_signal, "SIGKILL", 9)) and is_oom_unchanged:
        return "canceled"
    return "failed"


class StatusMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    # -- lifecycle ----------------------------------------------------------
    def set_status(
        self,
        status: str,
        *,
        ended_at: str | None = None,
        summary_metrics: dict | None = None,
        summary: dict | None = None,
        sync: bool = False,
        strict: bool | None = None,
        only_if_running: bool = False,
        is_end_named: bool = False,
    ):
        """``is_end_named``: a person chose ``ended_at`` (`probe run end --ended-at`), so the server ends the run
        there even over the end its writer sent while it ran; without it that end wins over this one."""
        summary = _one_summary(summary_metrics, summary)
        if status == "failed" and not only_if_running and not self._finish_called():
            # A script's own `failed` inside `except` files what it caught (finish() decided for its
            # own close; a guarded finalizer write is the launcher's, not the script's).
            from ... import diagnostics

            diagnostics.report_exception_in_flight(self, status)
        if status in _TERMINAL_STATUSES and self._lease is not None:
            # The open's snapshot writes are queued AHEAD of the verdict, never behind it (plan O3).
            self._settle_open_snapshot()
            if self._lease_protocol is None and sync:
                # No beat of this lease has answered yet: one bounded beat
                # learns which rules the run follows (and registers the lease).
                self._draining_beat(draining=False)
            if self._leased():
                # 2.8: a lease's writer RELEASES it with its verdict; the server closes on the worst one.
                return self._release_lease(
                    status,
                    ended_at=ended_at,
                    summary=summary,
                    sync=sync,
                    strict=strict,
                    is_end_named=is_end_named,
                )
            # A lease on a run NOT on leases closes as before 2.8, then releases (#2060 review, HIGH-1).
            lease, self._lease = self._lease, None
            try:
                data = self.set_status(
                    status,
                    ended_at=ended_at,
                    summary=summary,
                    sync=sync,
                    strict=strict,
                    only_if_running=only_if_running,
                    is_end_named=is_end_named,
                )
            finally:
                self._lease = lease
            # Only after a close that did not raise: a strict close that failed
            # must not be completed later by a queued release.
            self._send_release(status, sync=sync, strict=False)
            return data
        if status in _TERMINAL_STATUSES and not getattr(self, "_sends_terminal_status", True):
            # A non-zero rank on a SHARED run (interim, plan 2.8): rank 0 and the launcher own the close.
            self.stop_heartbeat()
            self._closed_status = status
            return self._data
        # 0205: `only_if_running` skips the write when the run is already terminal, so the finalizer
        # never overwrites a verdict the job wrote itself (DESIGN.md).
        if only_if_running:
            # RE-READ, never the cached row: trusting it let a launcher overwrite a child's `failed` (DESIGN.md).
            try:
                current = self._recorded_status()
            except Exception:
                # Cannot prove the run is open: do not write (the reaper ends it; a stomped verdict is lost).
                return None
            # `crashed` is the reaper's guess: a launcher holding the real exit code replaces it.
            if current in _TERMINAL_STATUSES and current != "crashed":
                return None
        if status in _TERMINAL_STATUSES:
            # Stop beating before the PATCH: a beat racing the flip is noise.
            self.stop_heartbeat()
            # The open's snapshot writes are queued AHEAD of the verdict, never behind it (plan O3).
            self._settle_open_snapshot()
            # Every close lands BEHIND this run's uploads: finish their credential scans first.
            self._promote_uploads_before_close(
                strict=(not self._client.fail_open) if strict is None else bool(strict)
            )
        if status in _TERMINAL_STATUSES and ended_at is None and not only_if_running:
            # I15d: a verdict this caller decides names its end (the one recorded, else now), so the server takes it
            # over a close it keeps for the run's data; a launcher's guarded finalizer names none and never does.
            from probe.sdk.run.metrics.values import _now

            ended_at = (self._data or {}).get("ended_at") or _now()
        if status in _TERMINAL_STATUSES:
            self._sent_close = (ended_at, summary, is_end_named)
        dropped_before = int(getattr(self._client, "dropped_writes", 0) or 0)
        body: dict[str, Any] = {"status": status}
        # 1.10: name this generation, so a superseded attempt's close is refused (known epochs only).
        if self.write_epoch is not None:
            body["write_epoch"] = self.write_epoch
        if ended_at is not None:
            body["ended_at"] = ended_at
            if is_end_named:
                body["ended_at_named"] = True
        if summary is not None:
            body.update(_summary_wire(summary))
        # `sync` is the caller's (finish() needs the row). Fail-open into the journal unless `strict` (the
        # CLI's `probe run end`); the terminal op is `admitted` past the queue cap (#2014 H5b). DESIGN.md.
        data = self._client.write(
            "PATCH",
            path_for(WriteOp.RUN_PATCH, self.id),
            body,
            sync=sync,
            strict=strict,
            admitted=status in _TERMINAL_STATUSES,
        )
        if data:
            self._data = data
        if status in _TERMINAL_STATUSES:
            self._closed_status = self._sent_verdict = status
            dropped = int(getattr(self._client, "dropped_writes", 0) or 0)
            self._was_verdict_dropped = data is None and dropped > dropped_before
            # This process ended the run (written, or journaled to land): tell
            # the session's daemon. Fire-and-forget, never raises.
            _daemon_channel.run_ended(self.id, status)
        return data

    def _recorded_status(self) -> str | None:
        """The run's status where its record lives (the server); an offline run reads its queue. A close the server
        keeps until the run's data is stored (`closing_status`, I15d) is the job's verdict already: a finalizer
        (`only_if_running`) never replaces it (0205)."""
        row = self._client.get_run(self.id)
        return row.get("closing_status") or row.get("status")
from probe.sdk.run.summary import _one_summary, _summary_wire  # noqa: E402 -- pieces need each other; the front door loads this one first
import probe.sdk.run.launch.daemon_channel as _daemon_channel  # noqa: E402 -- loaded before a close: a frozen home holds an import (S6b)
