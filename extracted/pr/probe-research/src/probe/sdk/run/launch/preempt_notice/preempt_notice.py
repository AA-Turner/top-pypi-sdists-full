"""PreemptNoticeWatcher: one daemon thread per process reads the cloud's preemption notice for every run this
process leads on this machine, and on a notice records it on each run and starts delivering queued writes.
Why and how: DESIGN.md."""

from __future__ import annotations

import getpass
import os
import sys
import tempfile
import threading
import time
import weakref
from collections.abc import Callable
from typing import Any

from probe.foundation.compat.compat import StrEnum
from probe.foundation.safe_warn import safe_warn
from probe.generated.api_paths import RUN_INTERRUPTIONS
from probe.sdk import errors
from probe.sdk.hardware.hardware import elect_leader
from probe.sdk.hardware.join_keys.cloud import request_metadata_with_headers

from .cloud_notice import DETECT_BUDGET_SECONDS, METADATA_URL, CloudNotice, MetadataRequester, PreemptNotice, pick_cloud_notice

ENV = "PROBE_PREEMPT_NOTICE"
#: Election locks of their own (the hardware collector's, same `elect_leader`, sit in the plain temp dir),
#: one folder per user: `probe-preempt-notice-<uid>`.
LOCK_DIR_PREFIX = "probe-preempt-notice"
#: Asking the clouds whether this is their VM: tries, and the wait between them (a slow metadata server
#: at start must not turn the watcher off for the life of the process). Try N gets N x 1 s.
DETECT_TRIES = 3
DETECT_RETRY_SECONDS = 2.0
#: How long the notice's stderr line waits for the runs' sends, all together (each send is 6 s at most by
#: its own deadline, but a relayed one can wait longer); a send still out is said as "still sending".
SEND_WAIT_SECONDS = 10.0


class SendOutcome(StrEnum):
    """What became of one run's notice, for the stderr line."""

    RECORDED = "recorded"
    #: The server answered ``{"recorded": false}``.
    NOT_RECORDED = "not_recorded"
    SERVER_TOO_OLD = "server_too_old"
    #: Probe did not answer: kept in the run's outbox, sent once Probe is back (outbox T9.19).
    QUEUED = "queued"
    #: Probe did not answer and the outbox could not keep it (full or broken): not noted, never sent.
    DROPPED = "dropped"
    FAILED = "failed"
    #: No answer yet when the line is printed.
    STILL_SENDING = "still_sending"


def is_enabled() -> bool:
    """On unless ``PROBE_PREEMPT_NOTICE`` is ``0``, ``false`` or ``off``."""
    return str(os.environ.get(ENV, "1")).strip().lower() not in ("0", "false", "off")


def is_open(run: Any) -> bool:
    """No terminal status recorded yet (a notice during ``finish()``'s drain is still sent), and its
    `Client` not closed (nothing could be sent on it)."""
    return getattr(run, "_closed_status", None) is None and not is_client_closed(run)


def is_client_closed(run: Any) -> bool:
    """Whether the run's `Client` was closed: its transport's HTTP client is (`Client.close`)."""
    transport = getattr(getattr(run, "_client", None), "transport", None)
    return bool(getattr(getattr(transport, "_http_client", None), "is_closed", False))


def get_lock_dir() -> str:
    """This user's election folder in the temp dir (another user's would refuse our lock files)."""
    getuid = getattr(os, "getuid", None)
    if getuid is not None:
        owner = str(getuid())
    else:
        try:
            owner = getpass.getuser()
        except Exception:  # noqa: BLE001 -- no user name: one shared folder is still a folder
            owner = "user"
    return os.path.join(tempfile.gettempdir(), f"{LOCK_DIR_PREFIX}-{owner}")


class PreemptNoticeWatcher:
    """Watches this machine's cloud for a preemption notice on behalf of the runs this process leads."""

    def __init__(
        self,
        *,
        base_url: str = METADATA_URL,
        request: MetadataRequester = request_metadata_with_headers,
        elect: Callable[..., bool] = elect_leader,
        lock_dir: str | None = None,
    ) -> None:
        self._base_url = base_url
        self._request = request
        self._elect = elect
        #: Computed on the thread on first use (`get_lock_dir`), never on the run's open.
        self._lock_dir = lock_dir
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        #: Runs handed in and not yet elected (on the thread), then the runs this process leads; weak.
        self._pending: list[weakref.ref] = []
        self._led: list[weakref.ref] = []
        #: Set once the metadata servers were asked: None while not asked, False off any cloud.
        self._cloud: CloudNotice | bool | None = None
        #: The notice, once one came: a run handed in later is sent it at once.
        self._notice: PreemptNotice | None = None
        #: An older server answered "no such route": no more notices from this process.
        self._is_refused_by_server = False

    @property
    def thread(self) -> threading.Thread | None:
        return self._thread

    def watch(self, run: Any) -> None:
        """Watch for ``run``. Never touches the network or the disk here, so a run opens as fast as before.
        A run with no write epoch (an older server) is not watched: its election key could never be won
        again on this machine. After a notice the run is covered at once, on a short thread of its own."""
        if getattr(run, "write_epoch", None) is None:
            return
        with self._lock:
            if self._cloud is False or self._stop.is_set():
                return
            notice = self._notice
            if notice is None:
                self._pending.append(weakref.ref(run))
                if self._thread is None:
                    thread = threading.Thread(target=self._main, name="probe-preempt-notice", daemon=True)
                    thread.start()  # kept only once started: a failed start leaves the next watch() to try
                    self._thread = thread
                return
        threading.Thread(
            target=self._handle_late_run, args=(run, notice), name="probe-preempt-notice-late", daemon=True
        ).start()

    def stop(self) -> None:
        """End the thread at its next wait (tests, a forked child)."""
        self._stop.set()

    def _main(self) -> None:
        try:
            # Elect first: a rank that leads no run never asks the metadata server (64 ranks asking at
            # once could be throttled and make the real leader decide it is off any cloud).
            if not self._choose_runs_or_exit():
                return
            if self._cloud is None:
                self._cloud = self._detect_cloud() or False
            cloud = self._cloud
            while cloud and not self._stop.is_set():
                notice = cloud.wait_for_notice(self._stop)
                if notice is not None and not self._stop.is_set():
                    self._handle_notice(notice)
                    return
                if not self._choose_runs_or_exit():
                    return
        except Exception:  # noqa: BLE001 -- a watcher that breaks must never reach the run
            pass
        finally:
            with self._lock:
                if self._thread is threading.current_thread():
                    self._thread = None

    def _detect_cloud(self) -> CloudNotice | None:
        """This machine's cloud, asked up to `DETECT_TRIES` times before deciding it has none."""
        for attempt in range(DETECT_TRIES):
            if attempt and self._stop.wait(DETECT_RETRY_SECONDS):
                return None
            cloud = pick_cloud_notice(self._base_url, self._request, DETECT_BUDGET_SECONDS * (attempt + 1))
            if cloud is not None:
                return cloud
        return None

    def _choose_runs_or_exit(self) -> bool:
        """Whether this process leads an open run, electing any handed in; with none left, the thread
        lets go (a later run starts a new one)."""
        while not self._choose_led_runs():
            if self._exit_if_idle():
                return False
        return True

    def _choose_led_runs(self) -> bool:
        """Elect each run handed in since the last pass; whether any run is still led and open."""
        with self._lock:
            pending, self._pending = self._pending, []
        for ref in pending:
            run = ref()
            if run is not None and is_open(run) and self._is_leader(run):
                self._led.append(ref)
        self._led = [ref for ref in self._led if ref() is not None and is_open(ref())]
        return bool(self._led)

    def _is_leader(self, run: Any) -> bool:
        """One watcher per run per machine: rank 0 by the launcher's rank variables, else the first process
        to take the lock. The epoch is in the key, so a reopened run elects afresh on the same machine."""
        if self._lock_dir is None:
            self._lock_dir = get_lock_dir()
        try:
            os.makedirs(self._lock_dir, mode=0o700, exist_ok=True)
        except OSError:
            pass  # elect_leader counts an unwritable lock dir as a win
        return bool(self._elect(f"{run.id}-e{run.write_epoch}", lock_dir=self._lock_dir))

    def _exit_if_idle(self) -> bool:
        """No run left to watch and none handed in: let the thread go (a later run starts a new one)."""
        with self._lock:
            if self._pending:
                return False
            self._thread = None
            return True

    def _handle_notice(self, notice: PreemptNotice) -> None:
        """Start delivering queued writes, record the notice on every run this process leads, say so once.
        The runs stay open: the process may still save before the machine goes."""
        with self._lock:
            self._notice = notice  # from here a run handed in is sent the notice by `watch`
        self._choose_led_runs()  # runs handed in during the last poll
        runs = [ref() for ref in self._led]
        self._deliver_and_send([run for run in runs if run is not None and is_open(run)], notice)

    def _handle_late_run(self, run: Any, notice: PreemptNotice) -> None:
        """A run handed in after the notice: elect it, then deliver and send as for the others."""
        try:
            if is_open(run) and self._is_leader(run):
                self._deliver_and_send([run], notice)
        except Exception:  # noqa: BLE001 -- never reaches the run
            pass

    def _deliver_and_send(self, runs: list, notice: PreemptNotice) -> None:
        """Each run, on threads of its own: its delivery starts at once (even when this server cannot take
        the notice), and its notice is sent, so one slow run never holds up another. Then the stderr line,
        after every send answered or `SEND_WAIT_SECONDS` in all."""
        kicked: list = []
        outcomes: dict[int, SendOutcome] = {}

        def send_one(run: Any) -> None:
            outcomes[id(run)] = self._send_notice(run, notice)

        kicks = [_run_on_thread(_start_delivery, (run, kicked), "probe-preempt-delivery") for run in runs]
        senders = [_run_on_thread(send_one, (run,), "probe-preempt-send") for run in runs]
        for run, sender in zip(runs, senders):
            if sender is None:  # no thread to send on: not sent, never run here past the cap
                outcomes[id(run)] = SendOutcome.FAILED
        deadline = time.monotonic() + SEND_WAIT_SECONDS
        for worker in (*kicks, *senders):  # all started already: waiting on one delays no other
            if worker is not None:
                worker.join(max(0.0, deadline - time.monotonic()))
        _say_noticed(notice, [(run, outcomes.get(id(run), SendOutcome.STILL_SENDING)) for run in runs], kicked)

    def _send_notice(self, run: Any, notice: PreemptNotice) -> SendOutcome:
        if self._is_refused_by_server:
            return SendOutcome.SERVER_TOO_OLD
        body = {"session_id": run.session_id, "write_epoch": run.write_epoch, **notice.to_body()}
        try:
            answer = run._client.send_preemption_notice(run.id, body)
        except errors.NotFoundError as exc:
            if not errors.is_route_absent(exc):
                return SendOutcome.FAILED  # this run is gone, not the route: the next run still sends
            self._refuse_further_sends()
            return SendOutcome.SERVER_TOO_OLD
        except errors.RosError as exc:
            from probe.sdk.delivery.sender.resend_rule import is_queueable

            # A dead network or a 5xx is queued; a 409 (a newer epoch owns the run), 403 or 422 is not.
            return _queue_notice(run, body) if is_queueable(exc) else SendOutcome.FAILED
        except Exception:  # noqa: BLE001 -- never reaches the run
            return SendOutcome.FAILED
        is_recorded = isinstance(answer, dict) and answer.get("recorded") is True
        return SendOutcome.RECORDED if is_recorded else SendOutcome.NOT_RECORDED

    def _refuse_further_sends(self) -> None:
        """An older server: no more notices from this process, and one warning however many sends saw it."""
        with self._lock:
            if self._is_refused_by_server:
                return
            self._is_refused_by_server = True
        # Outside the lock: a slow stderr or a warning handler that opens a run must never block `watch()`.
        safe_warn.warn(
            "probe: this Probe server does not record cloud preemption notices yet (404); "
            "the notice is not on the run, and this process sends no more"
        )


def _queue_notice(run: Any, body: dict) -> SendOutcome:
    """The notice into the run's outbox, never sent again from here: the machine may be gone in seconds, and the
    delivery `_start_delivery` kicked sends it once Probe answers. Not blocking: it never holds the run's close. A
    full or broken outbox drops it without raising (`QueuedSink.enqueue`): read off this block's own count, never
    the client's, which another thread's drop moves too (review of #6881 L2)."""
    from probe.sdk.delivery.sender import queue_only

    client = run._client
    try:
        with queue_only() as queued:
            client.write("POST", RUN_INTERRUPTIONS.format(run_ref=run.id), body, blocking=False)
    except Exception:  # noqa: BLE001 -- the outbox raised: said as not noted
        return SendOutcome.FAILED
    return SendOutcome.QUEUED if queued.is_all_landed else SendOutcome.DROPPED


def _run_on_thread(target: Callable, args: tuple, name: str) -> threading.Thread | None:
    """``target(*args)`` on a daemon thread; None, and the work skipped, when no thread can be started (run
    inline it could block every other run's send past `SEND_WAIT_SECONDS`)."""
    try:
        thread = threading.Thread(target=target, args=args, name=name, daemon=True)
        thread.start()
        return thread
    except RuntimeError:
        return None


def _start_delivery(run: Any, kicked: list) -> None:
    """The run starts delivering its queued writes, as for a SIGTERM's close; ``kicked`` collects it when
    the start went through."""
    try:
        run._start_delivery_for_close()
        kicked.append(run)
    except Exception:  # noqa: BLE001 -- the close kicks delivery again
        pass


#: How the stderr line names each outcome.
_OUTCOME_WORDS = {
    SendOutcome.RECORDED: "noted on",
    SendOutcome.NOT_RECORDED: "not recorded on",
    SendOutcome.SERVER_TOO_OLD: "the Probe server is too old to note it on",
    SendOutcome.QUEUED: "Probe did not answer; queued to note it on",
    SendOutcome.DROPPED: "Probe did not answer and the outbox could not keep it (full or broken); not noted on",
    SendOutcome.FAILED: "could not note it on",
    SendOutcome.STILL_SENDING: "still sending to",
}


def _say_noticed(notice: PreemptNotice, outcomes: list, kicked: list) -> None:
    """The one stderr line a notice prints: what was sent and noted, run by run."""
    ends = f" by {notice.ends_by.isoformat()}" if notice.ends_by is not None else ""
    parts = []
    if kicked:
        parts.append("sending queued writes now")
    for outcome, words in _OUTCOME_WORDS.items():
        names = [str(run.id) for run, sent in outcomes if sent is outcome]
        if names:
            parts.append(f"{words} {', '.join(names)}")
    said = "; ".join(parts) or "no open run to note it on"
    try:
        sys.stderr.write(f"probe: {notice.source.upper()} will reclaim this machine{ends} (preemption notice); {said}\n")
        sys.stderr.flush()
    except Exception:  # noqa: BLE001 -- a closed stderr says nothing
        pass
