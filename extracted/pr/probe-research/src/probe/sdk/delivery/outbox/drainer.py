"""Who drains a client's queue: the `Drainer` interface and `pick_drainer`, which picks the kind
ONCE per client (the Probe service, an in-process thread for an injected transport, or nobody);
DrainerMixin is Client's side."""

from __future__ import annotations
import os
import time
import warnings

from probe.foundation.compat.compat import StrEnum

#: The in-process exporter's interval, read once when a client picks its drainer (parity F2).
EXPORT_INTERVAL_ENV = "PROBE_EXPORT_INTERVAL_SEC"
#: A sandboxed job's own sender (N1) looks for queued writes this often between the wakes its writes give it,
#: as a worker looks past runs backing off (`outbox._LANE_LOOK_SECONDS`).
SANDBOX_EXPORT_INTERVAL_SECONDS = 2.0


class DrainerKind(StrEnum):
    """What delivers a client's queued writes."""

    #: The Probe service's own drain (plan D8), which a client asks for (`ServiceDrainer`).
    WORKER = "worker"
    #: The in-process exporter thread, sending through an injected transport (a server's, R7), or a
    #: sandboxed job's default one, the service's relay (N1).
    THREAD = "thread"
    #: Nobody on its own: `flush()`/`finish()`, or a forced kick, delivers.
    NONE = "none"


class Drainer:
    """The interface every kind implements, and the NONE kind itself: it delivers nothing on
    its own. ``kick(force=True)`` asks the service to drain the queue from any kind (a deferred
    finish, a hand-off), never past a custom transport the service cannot replay."""

    kind = DrainerKind.NONE

    def __init__(self, directory, *, can_fork: bool, credential_env: dict | None = None) -> None:
        self.directory = str(directory)
        self.can_fork = can_fork
        #: A credential held only in code, handed to the worker it starts (R5).
        self.credential_env = credential_env

    def wake(self) -> None:
        """After an enqueue: make sure someone delivers it soon. Runs per `log()`."""

    def kick(self, *, force: bool = False) -> None:
        """Ask the service to drain the queue, now. Forced kicks skip every throttle."""
        if not (force and self.can_fork):
            return
        from .. import outbox as outbox_worker

        try:
            outbox_worker.maybe_spawn(self.directory, **_with_credential(self.credential_env))
        except Exception:  # noqa: BLE001 -- best-effort; finish() waits for the drain
            pass

    def start_for_close(self) -> None:
        """A close is seconds away (a SIGTERM's grace): the service's drain starts now, so the close
        finds one running. Never past a custom transport; never raises."""
        if not self.can_fork:
            return
        from .drainers import detached

        try:
            detached.start_drain_now(self.directory, **_with_credential(self.credential_env))
        except Exception:  # noqa: BLE001 -- best-effort; the close kicks again
            pass

    def close(self, timeout: float | None = None) -> bool:
        """Stop delivering through this process; True when something was stopped."""
        return False


def _with_credential(credential_env: dict | None) -> dict:
    """`maybe_spawn`'s keyword, only when there is a code credential to hand over."""
    return {"credential_env": credential_env} if credential_env else {}


def export_interval_from_env() -> float | None:
    """`PROBE_EXPORT_INTERVAL_SEC` in seconds, or None (unset or malformed, warned)."""
    raw = os.environ.get(EXPORT_INTERVAL_ENV)
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        warnings.warn(
            f"ignoring malformed {EXPORT_INTERVAL_ENV}={raw!r}; expected seconds as a float",
            stacklevel=3,
        )
        return None


def is_sending_own_queue(api_url: str | None = None, *, should_keep_miss: bool = False) -> bool:
    """Does this process send its own queue (N1, D-N1-10): a sandboxed SDK the machine service serves,
    which drains no sandbox's folder (it answers `drain_in_process`)? Asked once per process."""
    from ....foundation.service_api import handoff

    return handoff.is_fenced_sdk_served(api_url, should_keep_miss=should_keep_miss)


def pick_drainer(client) -> Drainer:
    """The client's drainer, picked once at construction (D1): the Probe service's drain for every
    client on the default transport (plan D8; a token passed in code rides each ask, D11); the
    in-process thread for a client with a ``drain_interval``: an injected transport, which no service
    can replay (Probe's own servers, plan R7), or a sandboxed job's (`is_sending_own_queue`, N1);
    else none (`flush()` delivers)."""
    credential_env = getattr(client, "_worker_credentials", None)
    if client._drain_interval is not None:
        from .drainers.in_process import ThreadDrainer

        return ThreadDrainer(client)
    if client._auto_drain:
        from .drainers.service import ServiceDrainer

        return ServiceDrainer(client.journal.dir, credential_env=credential_env)
    return Drainer(client.journal.dir, can_fork=client._default_transport, credential_env=credential_env)


def _at_exit(callback) -> None:
    """`atexit.register`, by a name tests can point elsewhere: a callback that
    outlives pytest runs after every monkeypatch is undone."""
    import atexit

    atexit.register(callback)


class DrainerMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def _promote_waiting_at_exit(self, run_ref: str) -> None:
        """Make sure an upload this process queued for a background credential
        scan is promoted even if no drain could be asked for: at exit, promote
        what is still waiting for THIS
        process's runs -- not other processes' in a shared journal -- within
        `_EXIT_PROMOTE_SECONDS`, then kick delivery the way `_kick_drainer`
        would. Registered once. Normally a no-op: the worker or `finish()` got
        there first."""
        runs = self.__dict__.setdefault("_waiting_exit_runs", set())
        runs.add(run_ref)
        if len(runs) > 1 or getattr(self, "_waiting_exit_armed", False):
            return
        self._waiting_exit_armed = True
        journal_dir = str(self.journal.dir)
        spawn = self._default_transport and self._auto_drain
        credentials = getattr(self, "_worker_credentials", None)
        budget = self._EXIT_PROMOTE_SECONDS

        def promote() -> None:
            from .. import outbox as outbox_worker
            from ..journal.journal import Journal

            try:
                journal = Journal(journal_dir)
                deadline = time.monotonic() + budget
                promoted = 0
                for ref in sorted(runs):
                    left = deadline - time.monotonic()
                    if left <= 0:
                        break
                    promoted += journal.promote_waiting(run_ref=ref, timeout=left)
                if spawn and (promoted or journal.waiting()):
                    outbox_worker.maybe_spawn(journal_dir, **_with_credential(credentials))
            except Exception:  # noqa: BLE001 -- exit must not raise; items stay queued
                pass

        _at_exit(promote)

    def _kick_drainer(self, *, force: bool = False) -> None:
        """Wake the service's drain (plan D8); `Drainer.kick` says how.

        ``force`` (deferred finish, F3): skip the mode gate and the throttle -- a
        queued terminal status must not have its one kick swallowed -- but never
        the transport gate; a worker cannot replay an injected one."""
        self._drainer.kick(force=force)
