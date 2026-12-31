"""The watch: notice that a registered process is gone, and say so.

WHAT THIS REPORTS, AND WHAT IT DOES NOT. A sibling process cannot reap another
process, so this can never read an exit status the way `probe exec` reads its
own child's. What it can do -- and what nothing else in the system can -- is
observe that the process owning a run STOPPED EXISTING, at a known second,
while the run was still open.

That is worth reporting on its own for two reasons.

The server already infers a death, but only from silence: the heartbeat goes
stale after 900 seconds and the reaper sweeps every 120, so a dead run is
noticed somewhere between fifteen and seventeen minutes later. This notices in
one poll interval, and it is not an inference -- the process is gone or it is
not.

And the two facts are different facts. A stale heartbeat means "nothing has
reported recently", which a wedged process, a full disk and a network partition
all produce while the job is still alive. A vanished pid means the job is
actually gone. Only one of those is worth waking somebody for, and until now
they were indistinguishable.

WHY THE EVIDENCE IS WRITTEN AS A EVENT. Events are already client-writable,
already tenant-isolated, already attached to the run a reader opens. Findings
are not: `run_findings` is written server-side, and giving a node process its
own write door to that table is a larger claim than this phase needs. So the
agent records what it saw, and the server decides what it means -- which is
also the honest division, because this process knows a pid disappeared and
knows nothing whatsoever about why.

EVERYTHING HERE IS FAIL-OPEN. A watcher that cannot reach the API, cannot read
a registry entry or cannot import psutil records nothing and disturbs nobody.
It never signals, never kills and never touches a running process.
"""

from __future__ import annotations

import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from probe.sdk.run.watcher import registry

logger = logging.getLogger(__name__)

#: How often the registry is swept. A process death is an edge, so the only
#: cost of a short interval is a `psutil` call per live run, and the only cost
#: of a long one is delay in noticing. Ten seconds puts detection two orders of
#: magnitude inside the reaper's fifteen minutes while staying invisible.
DEFAULT_INTERVAL_SECONDS = 10.0

#: Nothing registered for this long and the watcher exits rather than idling
#: forever on somebody's laptop. A later run spawns a new one.
IDLE_EXIT_SECONDS = 900.0

#: A death the server could not take, or not act on yet, is told again on the next sweeps for this long.
ASK_AGAIN_SECONDS = 120.0
#: One death's requests end after this, so a server that hangs never keeps the other runs from being looked at.
REPORT_SECONDS = 30.0


def _tunable(name: str, fallback: float, env=None) -> float:
    """A cadence an operator can change without a release.

    The watcher is a DETACHED process: nobody holds a handle to it and nothing
    passes it arguments, so a module constant is unreachable once it is
    running. Both knobs are therefore read from the environment at startup,
    the way the hardware rail reads `PROBE_HW_INTERVAL` (`name` without its
    `PROBE_WATCHER_` prefix; `registry.get_setting` also reads the old `PROBE_BOX_`). A malformed value
    falls back rather than refusing to start -- this component must never be
    the reason a box has no watcher.
    """
    raw = registry.get_setting(name, env)
    if raw is None:
        return fallback
    try:
        return float(raw)
    except (TypeError, ValueError):
        logger.warning("box: ignoring malformed PROBE_WATCHER_%s=%r", name, raw)
        return fallback


#: The event this writes. Deliberately NOT `diagnostic`: that type carries a
#: scrubbed exception chain and `app/notifications/evidence.py` parses it as
#: one. A node observation is not a traceback and must not be read as one.
EVENT_TYPE = "node_event"

#: Event ids are minted by the CLIENT -- `TimelineEventCreate.id` is required and has no
#: default, so a payload without one is refused with a 422. That refusal is
#: silent by design here (reporting is best-effort and swallows), which is the
#: worst possible combination: every death would be noticed and none reported.
#: An integration test against the real router is what found it; the client
#: fake accepted anything.
#:
#: DETERMINISTIC, like the trajectory connector's ids, so the write is
#: idempotent. One process death is one event, and a watcher that somehow
#: reports it twice -- a retry, an overlapping sweep -- must upsert the same
#: row rather than leave two identical observations on the run.
_EVENT_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_DNS, "probe.box.node-agent")


def _event_id(run_id: str, pid: object, event: str) -> str:
    return str(uuid.uuid5(_EVENT_NAMESPACE, f"{run_id}:{pid}:{event}"))


def _client_for(entry: dict[str, Any]):
    """A client aimed at wherever this run reports. Built per entry, because a
    box can host runs from more than one context. The key the run's own queue keeps goes first
    (`_load_own_key`): a pod has no login. A registry entry names an address; the stored
    login goes only to the address it was stored for (D26, C1), and a watcher run for a fenced
    caller (`env.CALLER_FENCED_ENV`) reports only to an address this machine's config names. None: no key here."""
    from probe.foundation.service_api.env import CALLER_FENCED_ENV
    from probe.sdk import errors
    from probe.sdk.client.client import Client
    from probe.sdk.delivery.journal.journal import Journal
    from probe.sdk.delivery.service.callers import is_known_endpoint
    from probe.sdk.settings.settings import Settings, keep_stored_keys_home, load_context, resolve

    context = entry.get("context") or None
    base_url = entry.get("base_url") or None
    if base_url and os.environ.get(CALLER_FENCED_ENV) == "1" and not is_known_endpoint(base_url, {}):
        raise errors.UnroutableEndpointError(f"a fenced caller's registry entry names {base_url}: not reported")
    own_key = _load_own_key(entry)
    if own_key is not None:
        # Its own queue too: a write left there goes with that key, and is never in another run's way.
        return Client(settings=Settings(base_url=own_key["PROBE_BASE_URL"], token=own_key["PROBE_TOKEN"]),
                      journal=Journal(entry["queue_dir"]), async_writes=False)
    # `resolve`, the SDK's own settings merge: this called `Settings.load`, which never existed,
    # so every report failed (swallowed below) until X9 turned the watcher on.
    settings = keep_stored_keys_home(resolve(context=context, base_url=base_url), load_context(context), context)
    if not settings.get_api_bearer():
        return None
    # async_writes=False: this is a short-lived observer, not a training loop.
    # It should deliver now and find out immediately if it cannot.
    return Client(settings=settings, async_writes=False)


def _load_own_key(entry: dict[str, Any]) -> dict | None:
    """The key the queue of ``entry``'s run keeps (`kept_key`), for that run and the address it was kept for alone: the
    queue itself must name this entry, or an entry anybody wrote would report with any key kept on the machine."""
    from probe.sdk.delivery.outbox.kept_key import KeptKey
    from probe.sdk.settings.hosted import is_same_service

    kept = KeptKey.find(entry["queue_dir"]) if entry.get("queue_dir") else None
    if kept is None or not kept.claims.has_claim_of(str(entry.get("_path"))):
        return None
    env = kept.load_usable()
    if env is None or not env.get("PROBE_TOKEN") or not is_same_service(env.get("PROBE_BASE_URL"), entry.get("base_url")):
        return None
    return env


def _iso(epoch: float) -> str:
    """A tz-aware ISO timestamp, which `TimelineEventCreate` requires."""
    from datetime import datetime
    from probe.foundation.compat.compat import UTC

    return datetime.fromtimestamp(epoch, tz=UTC).isoformat()


@dataclass
class Death:
    """One registered process that is gone, and what the server was told about it so far."""

    entry: dict[str, Any]
    noticed_at: float = field(default_factory=time.time)
    _first_tried: float = field(default_factory=time.monotonic)
    #: The note is on the run, or was refused for good.
    is_noted: bool = False
    #: The server answered the report, with something other than "not yet".
    is_answered: bool = False
    has_recovery: bool = False

    @property
    def is_over(self) -> bool:
        return self.is_noted and self.is_answered

    def is_late(self) -> bool:
        """Asked again for long enough: the server's reaper is behind this."""
        return time.monotonic() - self._first_tried >= ASK_AGAIN_SECONDS

    def is_of(self, entry: dict[str, Any]) -> bool:
        return all(self.entry.get(name) == entry.get(name) for name in ("pid", "create_time", "registered_at"))


def report_vanished(entry: dict[str, Any], *, noticed_at: float | None = None, death: Death | None = None) -> bool:
    """Record that this run's process is gone. Returns whether all of it landed; else ask again (`sweep`). Nothing is
    queued here: a queued note would wait beside the run's own writes, and the next close of that run for it."""
    from probe.sdk.delivery.transport.deadlines import deadline_scope

    death = death or Death(entry, time.time() if noticed_at is None else noticed_at)
    try:
        client = _client_for(entry)
    except Exception as exc:  # noqa: BLE001 -- an unreachable context is not fatal
        logger.debug("box: no client for %s: %s", entry.get("run_id"), exc)
        return False
    if client is None:
        logger.debug("box: no key on this machine for %s", entry.get("run_id"))
        return False
    try:
        with deadline_scope(time.monotonic() + REPORT_SECONDS):
            death.is_noted = death.is_noted or _send_note(client, death)
            orphans = [] if death.has_recovery else _list_orphans(entry)
            # Before the run can read `crashed`: its files are not all stored.
            _say_outputs_pending(client, orphans)
            death.is_answered = death.is_answered or _report_writer_gone(client, entry)
        death.has_recovery = True
        _start_recoveries(orphans, _load_own_key(entry))
        return death.is_over
    except Exception as exc:  # noqa: BLE001 -- capture never raises at a caller
        logger.debug("box: could not report %s: %s", entry.get("run_id"), exc)
        return False
    finally:
        # One client per report: in the service's long-lived thread (X9) an unclosed one keeps its
        # connection pool. `close` never raises; the getattr spares test fakes without one.
        close = getattr(client, "close", None)
        if callable(close):
            try:
                close()
            except Exception:  # noqa: BLE001
                pass


def _send_note(client, death: Death) -> bool:
    """The `process_vanished` event. Whether it needs no other try: stored, or refused for good."""
    from probe.sdk.routes import WriteOp, path_for

    try:
        client.write("POST", path_for(WriteOp.TIMELINE_EVENTS, death.entry["run_id"]), _make_note(death), durable=False)
    except Exception as exc:  # noqa: BLE001
        logger.debug("box: note for %s not sent: %s", death.entry.get("run_id"), exc)
        return not _can_pass(exc)
    return True


def _make_note(death: Death) -> dict[str, Any]:
    entry, noticed = death.entry, death.noticed_at
    return {
        "timeline_events": [
            {
                "id": _event_id(entry["run_id"], entry.get("pid"), "process_vanished"),
                "event_type": EVENT_TYPE,
                "name": "process_vanished",
                # CLOSED, and instantaneous. An observation has no
                # duration -- the process was there and then was not --
                # so both ends are the moment it was noticed.
                #
                # Leaving `ended_at` unset was the first shape and was
                # wrong twice over: the event would sit open forever in
                # the UI, and `app/notifications/evidence.py` reads
                # OPEN timeline events to decide which phase a run died in. Only
                # the status saved it from rendering as "died inside
                # node_event/process_vanished", which is one predicate
                # away from being a lie in a crash email.
                "started_at": _iso(noticed),
                "ended_at": _iso(noticed),
                # Not `failed`: nothing here failed. The observation
                # succeeded; what it observed is in the attributes.
                "status": "completed",
                "attributes": {
                    "observer": "node-agent",
                    "event": "process_vanished",
                    # What was watched, so a reader can tell this from a
                    # guess. The host matters: on a multi-node job the
                    # box that lost the process is the one to look at.
                    "pid": entry.get("pid"),
                    "host": entry.get("host"),
                    "registered_at": entry.get("registered_at"),
                    "noticed_at": noticed,
                    # How long the process was alive as far as this
                    # watcher could see. Not the run's duration: the run
                    # may have been open before this process claimed it.
                    "observed_seconds": (
                        round(noticed - float(entry["registered_at"]), 1)
                        if entry.get("registered_at")
                        else None
                    ),
                },
            }
        ]
    }


def _report_writer_gone(client, entry: dict[str, Any]) -> bool:
    """SDK reliability 2.2: the same death, as a status report. The event above
    explains it; this lets the server end a sole-writer run now instead of
    after the reaper's window. Only to a server that declares the route, and
    only when the entry names the writer (entries from older SDKs do not).
    Whether it needs no other try: a server that still stores the run's points
    ends it only when asked again."""
    from probe.sdk.delivery.ops.ingest_queue import DATA_PENDING_CODE

    writer = entry.get("writer") or {}
    if not writer.get("session_id") or writer.get("write_epoch") is None:
        return True
    try:
        if not client.supports_feature("run_writer_gone"):
            return True
        answer = client.report_writer_gone(
            str(entry["run_id"]),
            {
                "session_id": str(writer["session_id"]),
                "write_epoch": int(writer["write_epoch"]),
                "observed_by": "node_agent",
                "host": entry.get("host"),
                "pid": entry.get("pid"),
                "sole_writer": bool(writer.get("sole_writer")),
            },
        )
    except Exception as exc:  # noqa: BLE001 -- the reaper still ends the run
        logger.debug("box: writer-gone for %s not sent: %s", entry.get("run_id"), exc)
        return not _can_pass(exc)
    return (answer or {}).get("reason") != DATA_PENDING_CODE


def _can_pass(exc: Exception) -> bool:
    from probe.sdk.delivery.ops.classify import classify

    return classify(exc) == "transient"


def _list_orphans(entry: dict[str, Any]) -> list:
    """The run's capture windows whose log helper is gone too. None for a fenced caller's watcher: a recovery reads
    files, which such a caller may not have read for it."""
    from probe.foundation.service_api.env import CALLER_FENCED_ENV
    from probe.sdk.capture.outputs.orphans import list_orphans

    return [] if os.environ.get(CALLER_FENCED_ENV) == "1" else list_orphans(str(entry["run_id"]))


def _say_outputs_pending(client, orphans: list) -> None:
    for orphan in orphans:
        orphan.say_pending(client)


def _start_recoveries(orphans: list, own_key: dict | None) -> None:
    for orphan in orphans:
        orphan.start_recovery(own_key)


def sweep(directory: Path | str | None = None, deaths: dict[str, Death] | None = None) -> dict[str, int]:
    """One pass. Returns a small tally for the caller's logs and for tests. ``deaths``: those of earlier passes that
    are not all told yet, by entry file; this pass asks again."""
    deaths = {} if deaths is None else deaths
    alive = gone = reported = 0
    for entry in registry.entries(directory):
        if not registry.is_local(entry):
            # Another machine's (or container's) run, in a directory a shared
            # HOME makes common: its pid means nothing here. Not ours to judge,
            # count or remove.
            continue
        if registry.process_is_alive(entry):
            alive += 1
            continue
        death = deaths.get(entry["_path"])
        if death is None or not death.is_of(entry):
            gone += 1
            death = deaths[entry["_path"]] = Death(entry)
        is_reported = report_vanished(entry, noticed_at=death.noticed_at, death=death)
        reported += is_reported
        if is_reported or death.is_late():
            # Removed either way. A run whose process is gone has nothing left to
            # watch, and an entry that could not be reported must not be retried
            # forever -- the server's reaper is still behind this as the backstop.
            _forget(entry)
    remaining = {entry["_path"] for entry in registry.entries(directory)} if deaths else set()
    for path in deaths.keys() - remaining:
        del deaths[path]
    return {"alive": alive, "gone": gone, "reported": reported}


def _forget(entry: dict[str, Any]) -> None:
    from probe.sdk.delivery.outbox.kept_key import KeptKey

    registry.remove_entry(entry)
    kept = KeptKey.find(entry["queue_dir"]) if entry.get("queue_dir") else None
    if kept is not None:
        kept.clear_if_empty(lock_timeout=1.0)  # it was kept for this report; a busy queue's drain clears it


def watch_forever(
    *,
    interval: float | None = None,
    idle_exit_seconds: float | None = None,
    directory: Path | str | None = None,
    now=time.monotonic,
    sleep=time.sleep,
    should_stop=lambda: False,
) -> dict[str, int]:
    """Sweep until nothing has been registered for `idle_exit_seconds`.

    Both cadences default to the environment rather than to a module constant
    bound at import: the watcher runs detached, so an operator who wants a
    different interval has no other way to ask for one. `now` and `sleep` are
    injectable so a test can drive this without spending the wall clock it
    describes. `should_stop` ends it between sweeps: the service's thread
    (`thread.WatcherThread`) passes its stop event, and that event's `wait` as `sleep`.
    """
    every = (
        _tunable("INTERVAL", DEFAULT_INTERVAL_SECONDS)
        if interval is None
        else float(interval)
    )
    if idle_exit_seconds is None:
        idle_exit_seconds = _tunable("IDLE_EXIT", IDLE_EXIT_SECONDS)
    if every <= 0:
        return {"alive": 0, "gone": 0, "reported": 0, "sweeps": 0}
    totals = {"alive": 0, "gone": 0, "reported": 0, "sweeps": 0}
    last_seen = now()
    deaths: dict[str, Death] = {}
    while not should_stop():
        tally = sweep(directory, deaths)
        totals["gone"] += tally["gone"]
        totals["reported"] += tally["reported"]
        totals["alive"] = tally["alive"]
        totals["sweeps"] += 1
        if tally["alive"] or tally["gone"] or deaths:
            last_seen = now()
        elif now() - last_seen >= idle_exit_seconds:
            return totals
        sleep(every)
    return totals


#: What turns the watcher off (A7). Anything else, or nothing set, is on.
OFF_VALUES = ("0", "false", "off", "no", "disabled", "disable")
#: The lease is an flock (`lease.py`), which Windows lacks: the watcher never ran there, and a
#: run registering would only leave entries nothing reads.
CAN_LEASE = os.name != "nt"


def enabled(env=None) -> bool:
    """ON BY DEFAULT since X9: a run's process can vanish on any machine, and
    the watcher only reads the process table. `PROBE_WATCHER=0` turns it off.
    `PROBE_BOX`, the old opt-in, is read when `PROBE_WATCHER` is unset, for one
    release, so a machine that chose `PROBE_BOX=0` stays off."""
    if not CAN_LEASE:
        return False
    env = os.environ if env is None else env
    for name in ("PROBE_WATCHER", "PROBE_BOX"):
        value = str(env.get(name) or "").strip().lower()
        if value:
            return value not in OFF_VALUES
    return True
