"""A producer process (a Ray actor, a trainer rank, a Harbor job) joining the run a launcher exported
(`PROBE_RUN_ID`) as a data-writing `rank` writer with its own outbox, and taking part in the
hardware node-leader election (RL plan §4, review C4)."""

from __future__ import annotations

import atexit
import os
import re
import uuid
import weakref
from typing import TYPE_CHECKING, Any

from ... import errors
from ...settings.settings import LAUNCH_ID_ENV

if TYPE_CHECKING:
    from ..run import Run

#: A producer's name in seals and plans (`validate_producer`): `rollout-0`, `trainer-0`.
PRODUCER_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:\-]{0,127}$")
#: How long a producer's release at exit may wait for its outbox; the rest stays queued for the
#: detached outbox worker, which outlives the process.
RELEASE_FLUSH_SECONDS = 10.0


def attach_producer(
    producer: str,
    *,
    run_id: str | None = None,
    client: Any = None,
    should_sample_hardware: bool | None = None,
    should_capture_logs: bool = True,
    should_wait_for_server: bool = True,
    write_epoch: int | None = None,
) -> Run:
    """This process's handle on the run, writing samples as ``producer``. A `rank` lease with no
    world size (closure never waits on a slot for it), a terminal status never sent, the lease
    released at exit with how the process ended. What the process prints is kept as its own log
    (``probe/run.rank<N>.log``, ``run.<pid>`` with no rank), unless a launcher on this host tees
    it or ``should_capture_logs`` is off (a helper process whose output its launcher already has).
    ``PROBE_MODE=disabled`` gives a handle that records nothing. Raises when there is no run
    to join; adapters catch it (fail open). ``should_wait_for_server`` off (N2): the handle is
    built from the run's id and ``PROBE_RUN_EPOCH`` with no request, so a slow or unreachable
    server never costs the process its writes (they journal); the lease registers on a thread
    once the server answers (`wait_for_lease`). It samples no hardware (the handle holds no
    `env_ref` to extend). ``write_epoch``: the run's epoch as its opener handed it (TRL's handoff),
    else ``PROBE_RUN_EPOCH``. A run named by anything but its id (or a deferred run's `local:<key>`),
    or no epoch (the attempt is the server's to say), still asks the server first."""
    from ..disabled import DisabledRun
    from ...settings.settings import Mode, resolve_mode

    if resolve_mode(None) is Mode.DISABLED:
        return DisabledRun(name=producer)  # type: ignore[return-value]
    if not PRODUCER_NAME.match(producer or ""):
        raise errors.ValidationError(f"producer {producer!r} must match {PRODUCER_NAME.pattern}")
    run_ref = run_id or os.environ.get("PROBE_RUN_ID", "").strip()
    if not run_ref:
        raise errors.ValidationError(
            "attach_producer() needs the run to join: PROBE_RUN_ID is not set. The process that "
            "opened the run exports it to its workers (a Ray runtime env, a launcher)."
        )
    if client is None:
        from ...client.client import Client

        client = Client()
    from ...client.ids import _is_uuid
    from ...client import LOCAL_RUN_PREFIX

    write_epoch = write_epoch if write_epoch is not None else _read_epoch()
    is_local = run_ref.startswith(LOCAL_RUN_PREFIX)
    if is_local:
        # A run whose create waits in an outbox (T9.8, or offline): the server cannot name it until that create lands,
        # so every producer joins it with no request (its first epoch, a fresh run's) and binds once it does.
        should_wait_for_server, write_epoch = False, write_epoch if write_epoch is not None else 1
    is_id = _is_uuid(run_ref) or is_local
    if should_wait_for_server or not is_id or write_epoch is None:
        handle = _attach_as_rank(client, run_ref, write_epoch)
    else:
        handle = client.attach_run_without_request(run_ref, write_epoch=write_epoch)
        should_sample_hardware = False
    launch_id = os.environ.get(LAUNCH_ID_ENV, "").strip()
    if is_local and launch_id and not client.settings.token:
        from ...delivery.offline import start_token_wait

        # A Ray worker of a deferred launch: its token comes through Ray's KV once the run's create lands (E9).
        start_token_wait(client, handle, launch_id)
    from .samples import RunSamples

    handle.__dict__["_samples_view"] = RunSamples(handle, producer)
    from ...hardware import wiring as hw_wiring

    handle._hw_monitor = hw_wiring.maybe_start(client, handle, should_sample_hardware)
    # A helper that samples nothing may still be the one that saves (Miles' trainer).
    hw_wiring.watch_checkpoint_disk(client, handle, None)
    if should_capture_logs:
        handle._start_capture(should_keep_files=False, log_name=_get_log_name())
    else:
        from ...capture.logs import early

        early.end_held_window()  # the tee `import probe` started has no run to own it here
    atexit.register(_release_at_exit, weakref.ref(handle))
    return handle


def _get_log_name() -> str:
    """A producer's own log: never the owner's ``probe/run.log``. A node's rank (SkyPilot) is shared by every
    producer on that node, so only a per-process rank names it."""
    from probe.foundation.process_rank import read_process_rank

    launched = read_process_rank(os.environ)
    if launched is None or launched.scheme.is_node_rank:
        return f"probe/run.{os.getpid()}.log"
    return f"probe/run.rank{launched.rank}.log"


def _read_epoch() -> int | None:
    raw_epoch = os.environ.get("PROBE_RUN_EPOCH", "").strip()
    return int(raw_epoch) if raw_epoch.isdigit() else None


def _attach_as_rank(client: Any, run_ref: str, write_epoch: int | None) -> Run:
    handle = client.attach_run(
        run_ref,
        heartbeat=True,
        attached=True,
        write_epoch=write_epoch,
        session_id=str(uuid.uuid4()),
        is_producer=True,
    )
    # One producer's ending is not the run's: its close is the lease release, never a status.
    handle._sends_terminal_status = False
    return handle


def wait_for_lease(handle: Any, seconds: float) -> bool:
    """Wait up to ``seconds`` for a no-request handle's lease to register, so its close releases it (`draining`
    while its outbox delivers); True at once for any other handle. Never raises."""
    registration = getattr(handle, "_lease_registration", None)
    if registration is not None:
        registration.join(seconds)
        return not registration.is_alive()
    return True


def _get_ending_status() -> str:
    """How this process is ending, as `probe.init()`'s exit hooks recorded it, else completed."""
    from ...fluent.exit import get_ending

    return get_ending() or "completed"


def release_producer(handle: Any) -> None:
    """End this producer's lease now, as its process's exit would (`PointsSender.close`); never raises."""
    if handle is None or getattr(handle, "_closed_status", None) is not None:
        return
    try:
        handle.finish(_get_ending_status(), flush_timeout=RELEASE_FLUSH_SECONDS)
    except Exception:  # noqa: BLE001 -- a release never raises
        pass


def _release_at_exit(handle_ref: weakref.ref) -> None:
    release_producer(handle_ref())
