"""Sink: where a write lands, chosen from the client's mode (variants in sinks/), and what
every sink does on the way: renew a detached run's lease, report a failure it swallows."""

from __future__ import annotations

import os
import time
import weakref
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Protocol, TypeVar

from ...foundation.compat.compat import StrEnum
from ...foundation.durable import home_look
from .. import routes
from .journal.hung_mount import OutboxNotAnswering, run_bounded

_Answer = TypeVar("_Answer")

#: Names a home look's helper thread (`run_on_home`): one per Probe state folder, so a stuck `XDG_STATE_HOME`
#: mount never skips the looks at the home's own (both are one folder, one helper, by default).
HOME_HELPER_KEY = "home"
#: How often a run's writes look at its lease (`_touch_run_lease`): it is renewed only once half spent (15 min).
LEASE_LOOK_EVERY_SECONDS = 60.0
#: ``runs folder:run ref`` -> when its writes next look at the lease (monotonic).
_next_lease_looks: dict[str, float] = {}

if TYPE_CHECKING:
    from .sender import SendPolicy


class SinkKind(StrEnum):
    """Which sink a client's writes land in."""

    DIRECT = "direct"  # sync writes: sent now; the outbox only when sending fails (never under strict)
    QUEUED = "queued"  # async writes: queued in the client's journal (the outbox, or an offline run's queue)
    FANOUT = "fanout"  # the best-effort hardware rail, queued behind the run's own writes


class HeldClient:
    """A delivery object's client, held weakly (`_client = HeldClient()`): the client owns its
    Delivery and sinks, and a strong reference back would keep a dropped client (its HTTP pool,
    its journal) alive until a garbage-collection pass instead of freeing it at once."""

    def __set_name__(self, owner: type, name: str) -> None:
        self._key = f"{name}_ref"

    def __get__(self, holder: Any, owner: type | None = None) -> Any:
        if holder is None:
            return self
        client = holder.__dict__[self._key]()
        if client is None:  # only reachable by keeping a sink after its client
            raise ReferenceError(f"the client this {type(holder).__name__} delivered for is gone")
        return client

    def __set__(self, holder: Any, client: Any) -> None:
        holder.__dict__[self._key] = weakref.ref(client)


class Sink(Protocol):
    """Where a prepared durable write lands. `queues` answers for one call's flags."""

    kind: SinkKind

    def queues(self, *, strict: bool, sync: bool) -> bool:
        """Whether a durable write with these flags is queued rather than sent now."""

    def land(
        self, method: str, path: str, body: dict | None, *, policy: "SendPolicy", blocking: bool, admitted: bool,
    ) -> Any:
        """Send or queue one prepared write under its `SendPolicy`: the parsed response when it
        was sent, else None."""


def run_on_home(look: Callable[[], _Answer], default: _Answer, folder: object, *, bound: float = 0.0) -> _Answer:
    """``look()``, a job's touch of Probe's folders in the home (the service folder an uninstall removes, a run's
    lease, a close's bookkeeping), on the helper thread of ``folder``, the Probe state folder it reads: its answer, or
    ``default`` when the home did not answer within `HAND_BACK_SECONDS`, is still stuck on an earlier look, or no
    helper thread can start (never on this thread). ``bound``: work that may take that long (a close's capture) starts
    only once the home answered one look, so a home that stopped answering costs one hand-back, never ``bound``. A
    home that stopped answering (a hard NFS mount whose server went away) never holds a job (cluster smoke S6)."""
    key = f"{HOME_HELPER_KEY}:{folder}"
    try:
        if bound > 0 and not run_bounded(key, lambda: is_answering(folder), bound=0.0, landing=False, can_skip=True):
            return default
        return run_bounded(key, look, bound=bound, landing=default, can_skip=True)
    except OutboxNotAnswering:
        return default


def is_answering(folder: object) -> bool:
    """One question to the filesystem ``folder`` is on: any answer counts, "not there" included. `statvfs`, never
    `stat` (Windows has none): an NFS client answers a `stat` from its attribute cache while the server is gone."""
    try:
        getattr(os, "statvfs", os.stat)(os.fspath(folder))  # type: ignore[arg-type]
    except (OSError, TypeError):
        pass
    return True


def get_state_folder() -> Path:
    """`<state>/probe`, the folder a close's bookkeeping lives in (capture, lineage, the watcher's registry): the key
    of its home helper, as the environment names it (`state_base`'s first call writes a test file in the home)."""
    from ...foundation.durable import homedir

    return homedir.get_named_state_base() / "probe"


home_look.set_home_look_runner(run_on_home)  # foundation's home touches (the service's start) take its bound too


def _touch_run_lease(
    path: str, *, base_url: str | None = None, spool_dir: str | None = None
) -> None:
    """Renew the auto-update lease of the run this write targets, looking at most once a minute per run.

    Uses the journal's own `routes.run_ref_of`, so the lease run is the barrier run. This runs
    before any answer from Probe, so an expired lease it revives (a detached run's quiet hour)
    is marked unconfirmed (`renew_lease_if_stale`); it still holds the box. Never raises:
    instrumentation must not break the write it rides on.
    """
    try:
        run_ref = routes.run_ref_of(path)
        if not run_ref:
            return
        from probe.foundation.durable import run_lock

        runs, now = run_lock.runs_dir(), time.monotonic()
        key = f"{runs}:{run_ref}"
        if _next_lease_looks.get(key, 0.0) > now:
            return  # looked within the minute: a thread hop per write would cost a busy trainer's GIL
        _next_lease_looks[key] = now + LEASE_LOOK_EVERY_SECONDS
        run_on_home(lambda: run_lock.renew_lease_if_stale(run_ref), None, runs.parent)
    except Exception as exc:  # noqa: BLE001 -- see docstring
        # Swallowed, but a lease that stops renewing makes a live run `untracked`.
        _capture_swallowed(exc, site="client.lease_renew", base_url=base_url, spool_dir=spool_dir)


def _capture_swallowed(
    exc: BaseException, *, site: str, base_url: str | None = None, spool_dir: str | None = None
) -> None:
    """Report a swallowed exception; lazy so `import probe` does not pull in the CLI.

    `diagnostics` reaches `probe.analytics` on its no-run leg. `base_url` is the
    backend THIS client talks to (from `probe.init(base_url=...)` or a named context)
    and gates the report against the self-host egress contract; the CLI config can
    name another backend. Omitted means suppressed, never guessed."""
    try:
        from .. import diagnostics as _diag

        _diag.capture_swallowed(exc, site=site, base_url=base_url, spool_dir=spool_dir)
    except Exception:  # noqa: BLE001 -- a reporter must never break a swallow
        pass
