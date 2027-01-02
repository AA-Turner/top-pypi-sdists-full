"""The owner side of an RL adapter's run (RL plan §6.7): open it (or resume it with a rewind), run every hook
fail-open, and close it with the terminal manifest and the producers' close barrier. Why: integrations/art/DESIGN.md."""

from __future__ import annotations

import asyncio
import atexit
import json
import logging
import os
import re
import tempfile
import threading
import uuid
import weakref
from collections.abc import Callable, Mapping
from typing import Any

from probe.generated.enums import ExitStatus
from probe.generated.records import CommandKind, RunType
from probe.sdk.values.run_type import LibraryRunType
from probe.sdk import errors
from probe.sdk.guard import Guard
from probe.foundation.safe_warn import safe_warn as _diagnostics
from probe.sdk.agent_session import ComposedName
from probe.sdk.client import LOCAL_RUN_PREFIX
from probe.sdk.settings.settings import LAUNCH_ID_ENV
from probe.sdk.settings.settings import env_run_id as _env_run_id



logger = logging.getLogger(__name__)

#: A per-run token's prefix (`app/accounts/auth/tokens/run_tokens.py`).
RUN_TOKEN_PREFIX = "probe_run_"
#: Runs an RL adapter opened in this process: another adapter's tracker never adopts one.
OPENED_RUNS: set[str] = set()
#: Under a launcher (`PROBE_RUN_ID`) these choose nothing: the launcher already chose the run.
_LAUNCHER_DROPPED = ("project", "experiment", "slug", "name", "question", "hypothesis", "external_id", "on_conflict")
#: `PROBE_*` names never copied into a Ray runtime env (Ray's dashboard shows it): its only credential is the run's.
SECRET_WORDS = ("TOKEN", "SECRET", "PASSWORD", "KEY")


#: The SDK's one guard, under its old name for one release (D30): fail open, counted on `run.losses`.
HookGuard = Guard


def open_run(
    *,
    name: str | None,
    external_id: str | None,
    rewind_step: int | None,
    config: Mapping[str, Any] | None,
    init_kwargs: Mapping[str, Any],
    resume_from: str | None = None,
    should_stamp_checkpoints: bool = False,
    guard: HookGuard | None = None,
) -> tuple[Any, bool]:
    """The run an adapter writes to and whether it opened it (so finishes it). A run the script opened
    with `probe.init()` is adopted; a launcher's (`PROBE_RUN_ID`) is joined. Otherwise a new run, keyed
    by ``external_id`` so a relaunch finds it: a resume reopens it with `Rewind(step=rewind_step)`
    (the run continues from that step), a fresh start retries it from scratch (`supersede`).

    ``should_stamp_checkpoints``: the adapter stamps each checkpoint with its attempt (`stamp_checkpoint`; verl,
    SkyRL), and ``resume_from`` is the checkpoint folder a resume loads, so the resume reopens exactly the attempt
    that wrote it. A checkpoint with no stamp of this job (an older CLI's) is found by name, as before. A job
    whose sent name and adapter name are both none or a library default (a ComposedName) gets a key nobody else
    has, so it is never filed as a retry of someone else's run. TRL keys its runs itself (`trl/run_key.py`) and opts out.
    ``guard``: the adapter's `HookGuard`, bound to the run so its failures count on `run.losses`.
    A run Probe cannot create now opens deferred (`local:<key>`, T9.8): its create waits in the outbox, and a resume
    or a fresh start lands as a retry of the run (E7). Its Ray workers get their token once it lands (`build_worker_env`)."""
    import probe

    active = probe.active_run()
    if active is not None and getattr(active, "_closed_status", None) is not None:
        active = None  # finished, but still bound in this scope: never written to again
    if active is not None and str(active.id) not in OPENED_RUNS:
        return _bind_guard(active, guard), False
    kwargs: dict[str, Any] = {"name": name, **dict(init_kwargs)}
    if _env_run_id():
        for key in _LAUNCHER_DROPPED:
            kwargs.pop(key, None)
        run = probe.init(**{key: value for key, value in kwargs.items() if value is not None})
        if config is not None:
            send_missing_config(run, config)
        return _bind_guard(run, guard), False
    if config is not None:
        kwargs.setdefault("config", dict(config))
    owns_key = should_stamp_checkpoints and external_id is not None and "external_id" not in init_kwargs
    is_minted = False
    stamped = read_checkpoint_attempt(resume_from, external_id) if owns_key and rewind_step is not None and resume_from else None
    if stamped is not None:
        external_id = stamped
    elif owns_key and _is_unchosen(kwargs.get("name")) and _is_unchosen(name):
        # Neither the name sent (init kwargs win) nor the adapter's names the job: none (verl's empty experiment,
        # SkyRL's empty run_name) or a library default.
        # A library default names nobody's run: a key nobody else has. A resume whose checkpoint names no attempt
        # of this job continues in a new run rather than rewind the team-wide name's (someone else's points).
        if rewind_step is not None:
            _diagnostics.warn(
                f"probe: the checkpoint this job resumes from records no run of {external_id!r} (saved by an older "
                "CLI, or not written); it continues in a new run."
            )
            rewind_step = None  # a key nobody has: nothing to rewind (and offline refuses a Rewind)
        external_id, is_minted = make_unique_key(external_id), True
    if external_id is not None:
        kwargs.setdefault("external_id", external_id)
        kwargs.setdefault("on_conflict", probe.Rewind(step=rewind_step) if rewind_step is not None else "supersede")
    if kwargs.get("project") is None and kwargs.get("experiment") is None:
        kwargs["project"] = probe.FROM_ENV
    if active is not None:
        kwargs.setdefault("reinit", "create_new")  # another adapter's open run stays open and bound
    # Only a run this adapter creates is born `rl`; an adopted or joined one is someone's choice to keep
    # (the server marks it `rl` on its first sample batch when nobody declared a type).
    kwargs.setdefault("run_type", LibraryRunType(RunType.RL))
    run = probe.init(**{key: value for key, value in kwargs.items() if value is not None})
    OPENED_RUNS.add(str(run.id))
    if is_minted:
        # An offline run's handle carries no external_id. A minted key cannot collide when `probe sync` delivers
        # it, so it is the attempt's; a chosen name may become `-r2` there, so it is never stamped from here.
        OPENED_KEYS[str(run.id)] = external_id
    return _bind_guard(run, guard), True


def _bind_guard(run: Any, guard: HookGuard | None) -> Any:
    if guard is not None:
        guard.bind(run)
    return run


def setup_pause(run: Any, guard: HookGuard) -> None:
    """Declare `pause` on ``run`` (D23): this process reaches a step boundary that takes the run's asks (a trainer's
    once-per-step metrics row through `run.log()`, Harbor's next trial start) and holds there while paused. Fail
    open: a failure costs the run its pause, never the job."""
    if hasattr(run, "on"):
        guard.call("pause and resume", run.on, CommandKind.PAUSE)


def setup_async_pause(run: Any, guard: HookGuard) -> None:
    """An asyncio trainer's pause (ART, D23): declared as `setup_pause` does, but the run's asks are taken only at
    `hold_while_paused`, in a worker thread, so a `run.log()` on the event loop never holds the loop (and the rollouts
    in flight on it). Fail open."""
    setup_pause(run, guard)
    box = getattr(run, "_commands", None)
    if box is not None:
        box.is_shared = True  # `run.log()` leaves the asks to the step boundary (`RunCommandsMixin._run_due_commands`)


async def hold_while_paused(run: Any, guard: HookGuard) -> None:
    """At an asyncio trainer's step boundary (ART's `backend.train`): the run's asks, and a pause's hold until a
    resume, in a worker thread. The awaiting step waits; the event loop, its rollouts and the beat go on."""
    if run is not None and getattr(run, "_commands", None) is not None:
        await asyncio.to_thread(guard.call, "pause and resume", run.sync_commands)


def send_missing_config(run: Any, config: Mapping[str, Any]) -> None:
    """A joined run (`PROBE_RUN_ID`) gets the trainer's config keys it lacks; a key already on the run (a person's,
    or another process's) is kept: the server's merge is new-wins, so those are never sent."""
    try:
        stored = getattr(run, "config", None) or {}
        missing = {key: value for key, value in dict(config).items() if key not in stored}
        if missing:
            run.update_config(missing, allow_val_change=True)
    except Exception as exc:  # noqa: BLE001 -- fail open: a config Probe cannot send never costs the run
        logger.warning("Probe could not add the trainer config to the joined run (%s: %s)", type(exc).__name__, exc)


def close_run(
    run: Any,
    samples: Any,
    *,
    final_step: int | None,
    should_finish: bool,
    status: str | None,
    wait_seconds: float | None = None,
    flush_timeout: float | None = None,
    should_release_workers: bool = False,
) -> None:
    """The owner's close: the terminal manifest, this producer's held parts journaled, the barrier that
    waits (``wait_seconds``, default `PROBE_SAMPLES_CLOSE_WAIT`; 0 skips it) for every declared producer's last
    seal, then the run's own finish when this adapter opened it. ``should_release_workers`` (a Ray launcher, whose
    job has ended): behind the barrier, it waits (bounded) for its workers that are still delivering
    (`wait_for_worker_leases`, D30), then releases the leases they still hold with ``status``
    (`release_worker_leases`), so the run ends at this close. ``flush_timeout`` bounds the whole close: the wait and
    the release each take at most a quarter of what is left, the finish's delivery the rest."""
    import time

    # One deadline for the whole close (a SIGTERM's `PROBE_SIGTERM_FLUSH_SECONDS`): the release and the finish
    # share it, so the close never outlasts the budget a SIGKILL follows.
    deadline = None if flush_timeout is None else time.monotonic() + max(flush_timeout, 0.0)
    manifest: dict[str, Any] = {"is_closed": True}
    if final_step is not None:
        manifest["final_step"] = final_step
    samples.plan(**manifest)
    samples.close()
    if wait_seconds is None or wait_seconds > 0:
        samples.wait_for_producers(timeout=wait_seconds)
    if should_release_workers and status is not None:
        wait_for_worker_leases(run, seconds=_get_share_left(WORKER_WAIT_SECONDS, deadline))
        release_worker_leases(run, status, seconds=_get_share_left(WORKER_RELEASE_SECONDS, deadline))
    if should_finish:
        import probe
        from probe.sdk import fluent

        args = () if status is None else (status,)
        kwargs = {} if deadline is None else {"flush_timeout": max(deadline - time.monotonic(), 0.0)}
        if probe.active_run() is run:
            fluent.finish(*args, **kwargs)  # also unbinds it, so the next `probe.init()` opens a new run
        else:
            run.finish(*args, **kwargs)
        OPENED_RUNS.discard(str(run.id))


def _get_share_left(seconds: float, deadline: float | None) -> float:
    """``seconds``, but at most a quarter of what is left before ``deadline``: the finish delivers the run's own
    backlog."""
    import time

    return seconds if deadline is None else min(seconds, max(deadline - time.monotonic(), 0.0) / 4)


#: The most a launcher's close spends releasing its workers' leases (one request, `release_worker_leases`).
WORKER_RELEASE_SECONDS = 10.0
#: The most a launcher's close waits for its workers still delivering (`wait_for_worker_leases`), how often it looks,
#: and how often it says so.
WORKER_WAIT_SECONDS = 120.0
WORKER_POLL_SECONDS = 2.0
WORKER_PROGRESS_SECONDS = 30.0
#: The lease state of a writer that finished and is still delivering its backlog (`GET /v1/runs/{id}/writers`).
DRAINING = "draining"
#: The most a Ray training worker waits, after queueing an update, for it to reach its disk journal (D30).
STEP_FLUSH_SECONDS = 5.0


def flush_worker_points(sender: Any) -> None:
    """A Ray training worker queued an update on ``sender`` (a `PointsSender`): wait, bounded, until it is journaled
    (N1). Ray stops its workers before their exit flush runs, so what sits in the sender's memory at the job's end
    would be lost; on disk the outbox still delivers it. Only once joined: training never waits on a join."""
    if getattr(sender, "run", None) is not None:
        sender.flush(STEP_FLUSH_SECONDS)


def wait_for_worker_leases(run: Any, *, seconds: float = WORKER_WAIT_SECONDS,
                           say: Callable[[str], None] | None = None) -> int:
    """The job ended: wait up to ``seconds`` while a lease stamped with this launcher's launch id (`build_worker_env`)
    on the run's current epoch is `draining` (its worker finished and is still delivering what it logged), a line
    every `WORKER_PROGRESS_SECONDS`. Past it, one warning names each host left and `probe outbox drain`, the command
    that sends what those hosts still hold (D30). A run with no workers of ours, not on leases, offline or disabled
    sends nothing. Never raises. Returns the workers still delivering."""
    import time

    if run is None or getattr(run, "disabled", False):
        return 0
    run_id, launch_id = str(getattr(run, "id", "")), LAUNCH_IDS.get(str(getattr(run, "id", "")))
    client, leased = getattr(run, "_client", None), getattr(run, "_leased", None)
    if not launch_id or client is None or not callable(leased) or not leased():
        return 0
    from probe.sdk.delivery.transport.deadlines import deadline_scope

    say = say or (lambda line: logger.warning("%s", line))
    deadline, next_line = time.monotonic() + max(seconds, 0.0), time.monotonic() + WORKER_PROGRESS_SECONDS
    draining: list[Mapping[str, Any]] = []
    while True:
        try:
            with deadline_scope(max(deadline, time.monotonic() + WORKER_POLL_SECONDS)):  # one read never outlasts it
                draining = _list_draining_workers(client, run_id, launch_id)
        except Exception as exc:  # noqa: BLE001 -- the release and the server's sweep still end the run
            logger.debug("probe: could not read this job's workers on run %s (%s: %s)", run_id, type(exc).__name__,
                         exc)
            return 0
        now = time.monotonic()
        if not draining or now >= deadline:
            break
        if now >= next_line:
            next_line = now + WORKER_PROGRESS_SECONDS
            say(f"probe: {len(draining)} of this job's workers are still sending what they logged "
                f"(waiting up to {deadline - now:.0f} s more)")
        time.sleep(min(WORKER_POLL_SECONDS, max(deadline - now, 0.0)))
    if draining:
        hosts = sorted({str(writer.get("host") or "an unnamed host") for writer in draining})
        say(f"probe: {len(draining)} of this job's workers did not finish sending what they logged on run {run_id}; "
            f"it waits in their outbox. Send it with `probe outbox drain` on: {', '.join(hosts)}")
    return len(draining)


def _list_draining_workers(client: Any, run_id: str, launch_id: str) -> list[Mapping[str, Any]]:
    """This launch's leases on the current epoch whose writer is still delivering."""
    writers = client.list_writers(run_id) or []
    return [writer for writer in writers if isinstance(writer, Mapping) and writer.get("current")
            and str(writer.get("launch_id") or "") == launch_id and writer.get("state") == DRAINING]
#: The launch id this process's Ray workers carry, by run id (`build_worker_env` -> `PROBE_LAUNCH_ID`): their
#: leases are stamped with it, so the launcher releases its own workers' leases and nobody else's.
LAUNCH_IDS: dict[str, str] = {}


def get_launch_id(run: Any) -> str:
    """This launcher's id for its job's workers on ``run``: minted once per run and process."""
    return LAUNCH_IDS.setdefault(str(run.id), str(uuid.uuid4()))


def release_worker_leases(run: Any, status: str, *, seconds: float = WORKER_RELEASE_SECONDS) -> int:
    """The job ended: release, with its ``status``, the writer leases its Ray workers still hold on ``run``.

    Ray stops a job's workers when its driver exits, before their exit hooks can release anything, and a lease
    still beating keeps a `leases` run `running` until it expires and the server's sweep closes it, minutes after
    the job (rl-trajectory-gaps smoke 3: ~4.5 min). So the launcher, which knows the job ended, releases them: one
    request (`POST /v1/runs/{id}/launches/{launch_id}/release`) that ends, in one transaction, the leases stamped
    with this launcher's launch id (`build_worker_env`), so a joined run's opener (a notebook) or a sidecar writing
    the same run is never touched. The server skips this process's own lease, a `probe exec` launcher's, a
    draining one (its writer releases itself once its backlog is delivered) and every lease once a newer epoch
    owns the run (409). Call it behind the close barrier, so the workers' last seals are in. Bounded by
    ``seconds``; a run not on leases, one whose workers this process never started, an offline or a disabled
    one sends nothing. A failure or a lease left live is a warning, and the server's sweep still ends the run.
    Never raises. Returns how many it released."""
    if run is None or status not in set(ExitStatus) or getattr(run, "disabled", False):
        return 0
    run_id = str(getattr(run, "id", ""))
    launch_id = LAUNCH_IDS.get(run_id)
    if run_id.startswith(LOCAL_RUN_PREFIX):
        from probe.sdk.delivery.offline.worker_token import end_token_publish

        # A deferred launch (E9): its token leaves Ray's KV now, and its workers that exited before it arrived are
        # named on the run's losses, which its close then reports.
        end_token_publish(run, launch_id)
    lease = getattr(run, "_lease", None)
    leased = getattr(run, "_leased", None)
    client = getattr(run, "_client", None)
    if not launch_id or not lease or not callable(leased) or not leased() or client is None:
        return 0  # no worker of ours, or not on the lease rules: a worker's release changes nothing there
    import time

    from probe.sdk.delivery.transport.deadlines import deadline_scope

    body = {"write_epoch": int(getattr(run, "write_epoch", None) or 1), "exit_status": str(status),
            "session_id": str(lease.get("session_id") or getattr(run, "session_id", "") or "") or None}
    try:
        with deadline_scope(time.monotonic() + max(seconds, 0.0)):
            # Through the outbox (A19), as a writer's own release (`run/closing/lease.py`): a 5xx or no answer queues
            # it behind the run's data, and the server's answer once it lands ends the run.
            answer = client.write("POST", f"/v1/runs/{run_id}/launches/{launch_id}/release", body, sync=True,
                                  strict=False, raise_permanent=True, admitted=True)
    except errors.ConflictError:
        logger.debug("probe: a newer attempt owns run %s; its leases are not this job's to end", run_id)
        return 0
    except errors.NotFoundError as exc:
        logger.warning("probe: the server did not release this job's workers on run %s (%s); it ends the run "
                       "once their leases expire, in a few minutes", run_id, exc)
        return 0
    except Exception as exc:  # noqa: BLE001 -- the server's lease sweep still ends the run
        logger.warning("probe: releasing this job's workers on run %s failed (%s: %s); the server ends the run "
                       "once their leases expire, in a few minutes", run_id, type(exc).__name__, exc)
        return 0
    if answer is None:
        logger.warning("probe: Probe did not answer the release of this job's workers on run %s; it is queued and "
                       "sent once Probe answers", run_id)
        return 0
    answer = answer if isinstance(answer, Mapping) else {}
    if left := int(answer.get("left") or 0):
        logger.warning("probe: %d of this job's workers on run %s still hold a live lease (delivering what they "
                       "logged); the run ends once they release it, or at the server's sweep", left, run_id)
    return int(answer.get("released") or 0)


def get_ending_status(exc: BaseException | None) -> str:
    """A job's verdict from how its trainer call ended, read as `probe.init()`'s exit hooks read a script's: it
    returned -> completed; Ctrl-C -> canceled; `sys.exit(code)` -> completed for 0, else failed; anything else
    raised -> failed."""
    if exc is None:
        return ExitStatus.completed
    if isinstance(exc, KeyboardInterrupt):
        return ExitStatus.canceled
    if isinstance(exc, SystemExit):
        from probe.sdk.run import status_for_system_exit

        return status_for_system_exit(exc.code, exc.__context__)[0]
    return ExitStatus.failed


def close_at_exit(tracker: Any) -> None:
    """At interpreter exit, ``tracker.close_at_exit()`` once: registered after the run opened, so it runs
    before `probe.init()`'s own exit hooks, which then give the run its exit status."""
    ref = weakref.ref(tracker)

    def _close() -> None:
        found = ref()
        if found is not None:
            try:
                found.close_at_exit()
            except Exception:  # noqa: BLE001 -- nothing raises at exit
                pass

    atexit.register(_close)


def get_worker_settings(environ: Mapping[str, str]) -> dict[str, str]:
    """This driver's `PROBE_*` settings a Ray worker may see: never a credential (`SECRET_WORDS`), nor the driver's own
    failed join (the worker is given its run)."""
    from probe.sdk.run.launch.execute import UNJOINED_RUN_ENV

    return {name: value for name, value in environ.items()
            if name.startswith("PROBE_") and name != UNJOINED_RUN_ENV and not any(word in name for word in SECRET_WORDS)}


def build_worker_env(run: Any, environ: Mapping[str, str], *, worker_token_env: str) -> dict[str, str]:
    """What a launcher's Ray workers need to join ``run`` as producers: its id and epoch, this launch's id
    (`get_launch_id`: their leases carry it, so `release_worker_leases` ends theirs only), the server, and a
    credential that can write this one run only (``worker_token_env`` when set, the launcher's own when it is
    already a run token, else a minted one). A Ray runtime env shows in Ray's dashboard, so the researcher's own
    token never goes there: no run token, no worker credential (workers then warn and record nothing). A run
    waiting for Probe (`local:<key>`) has no token yet: its workers take it from Ray's KV once it lands (E9)."""
    run_id = getattr(run, "id", None)
    if not run_id or getattr(run, "disabled", False):
        return {}
    client = getattr(run, "_client", None)
    # The launch id stamps each worker's lease, so this launcher releases its own workers' and nobody else's.
    env = {"PROBE_RUN_ID": str(run_id), LAUNCH_ID_ENV: get_launch_id(run)}
    if epoch := getattr(run, "write_epoch", None):
        env["PROBE_RUN_EPOCH"] = str(epoch)
    base_url = getattr(getattr(client, "settings", None), "base_url", None)
    if base_url:
        from probe.sdk.settings.ca_bundle import get_job_ca_env

        env.update({"PROBE_BASE_URL": str(base_url), **get_job_ca_env(str(base_url))})
    token = environ.get(worker_token_env) or _get_run_scoped_token(environ)
    if not token and str(run_id).startswith(LOCAL_RUN_PREFIX):
        from probe.sdk.delivery.offline import start_token_publish

        # Deferred (T9.8): no token can exist before the create lands. The workers queue with none, and take this
        # run's token from Ray's KV once the driver mints it (E9).
        start_token_publish(run, env[LAUNCH_ID_ENV], worker_token_env)
        return env
    token = token or _mint_run_token(client, run, worker_token_env)
    if token:
        env["PROBE_TOKEN"] = token
    return env


def _get_run_scoped_token(environ: Mapping[str, str]) -> str | None:
    """The launcher's own credential when it is already this run's (`probe exec` hands a job a `probe_run_`
    token, which cannot mint another; over ssh it arrives as PROBE_RUN_TOKEN): it records this one run and nothing
    else."""
    from probe.sdk.settings.settings import read_env_token

    token = read_env_token(environ) or ""
    return token if token.startswith(RUN_TOKEN_PREFIX) else None


def _mint_run_token(client: Any, run: Any, worker_token_env: str) -> str | None:
    """A `probe_run_` token for this run (`POST /v1/runs/{id}/tokens`), a 503 or lost reply retried inside init's
    patience (A18; never queued, D9); None, warned, when the server or the credential cannot mint one (a
    project-bound token cannot: set ``worker_token_env``). It lives a day, renewed while the run is open
    (`_extend_run_token`), as a deferred run's does: Ray's runtime env outlives a driver killed by SIGTERM or OOM."""
    from probe.sdk.delivery.offline.worker_token import MINT_REFUSED, WORKER_TOKEN_TTL_SECONDS
    from probe.sdk.delivery.transport.deadlines import patience
    from probe.sdk.settings.settings import init_timeout_seconds

    try:
        with patience(init_timeout_seconds()):
            minted = client.mint_run_token(str(run.id), ttl_seconds=WORKER_TOKEN_TTL_SECONDS)
    except Exception as exc:  # noqa: BLE001 -- fail closed: workers get no credential, never ours
        logger.warning(MINT_REFUSED, type(exc).__name__, exc, worker_token_env)
        return None
    token = minted.get("token") if isinstance(minted, dict) else None
    if not (isinstance(token, str) and token):
        return None
    _keep_renewing(run, minted.get("expires_at"))
    return token


#: Runs whose workers' token this process renews, by id: a weak reference to the latest handle that minted (a resume
#: in this process replaces it), which the run's one renewal thread reads again at each wake.
_RENEWING: dict[str, weakref.ref] = {}
_RENEWING_LOCK = threading.Lock()


def _keep_renewing(run: Any, expires_at: Any) -> None:
    """Have ``run``'s id renewed while its latest handle is open: one thread per run id, started on the first mint."""
    run_id = str(run.id)
    try:
        latest = weakref.ref(run)
    except TypeError:  # a handle that takes no weak reference (a test double) is not renewed
        return
    with _RENEWING_LOCK:
        is_renewing = run_id in _RENEWING
        _RENEWING[run_id] = latest
    if is_renewing:
        return
    try:
        threading.Thread(target=_extend_run_token, args=(run_id, expires_at),
                         name="probe-worker-token-renew", daemon=True).start()
    except Exception:  # noqa: BLE001 -- no thread: the next mint of this run tries again
        with _RENEWING_LOCK:
            _RENEWING.pop(run_id, None)


def _get_renewing_client(run_id: str) -> Any:
    """The client of ``run_id``'s latest handle while it is open; else None, and the run leaves `_RENEWING` under the
    same lock, so a later handle's mint starts a new thread."""
    from probe.sdk.run.launch import open_runs

    with _RENEWING_LOCK:
        latest = _RENEWING.get(run_id)
        run = latest() if latest is not None else None
        if run is None or not open_runs.is_open(run):
            _RENEWING.pop(run_id, None)
            return None
        return run._client


def _extend_run_token(run_id: str, expires_at: Any) -> None:
    """Mint again every `RENEW_SECONDS` while the run's latest handle is open, which moves the run's one expiry (the
    server keeps the later one, so it never shortens one). A 401 is tried again every minute or so, as the deferred
    path's (`worker_token._Minter`): the client reads this machine's login again, and a `probe login` before the
    expiry keeps the workers writing (warned once per run of 401s). Stops once the run closes or Probe refuses
    (warned)."""
    from probe.sdk.delivery.offline import worker_token

    pause, is_signed_out, is_left = worker_token.RENEW_SECONDS, False, False
    try:
        while not _STOP_RENEWING.wait(pause):
            client = _get_renewing_client(run_id)
            if client is None:
                is_left = True
                return
            pause, is_signed_out, expires_at = _mint_renewal(client, run_id, is_signed_out, expires_at)
            del client  # never held across the wait: a closed run's client is collected
            if pause is None:
                return
    finally:
        if not is_left:
            with _RENEWING_LOCK:
                _RENEWING.pop(run_id, None)


def _mint_renewal(client: Any, run_id: str, is_signed_out: bool, expires_at: Any) -> tuple[float | None, bool, Any]:
    """One renewal: (the wait before the next one, None to stop; whether it was a 401; the token's expiry now)."""
    from probe.sdk.delivery.offline import worker_token
    from probe.sdk.delivery.sender.resend_rule import is_queueable

    try:
        minted = client.mint_run_token(run_id, ttl_seconds=worker_token.WORKER_TOKEN_TTL_SECONDS)
    except Exception as exc:  # noqa: BLE001 -- a 401 waits for a login, a refusal ends it, no answer waits
        ends_at = expires_at or "its expiry"
        if isinstance(exc, errors.AuthError) and not isinstance(exc, errors.UnroutableEndpointError):
            if not is_signed_out:
                status = getattr(exc, "status", None) or type(exc).__name__
                env = worker_token._get_env_credential(getattr(client, "settings", None))
                if env:
                    logger.warning(worker_token.RENEW_ENV_REFUSED, env, status, run_id, ends_at)
                else:
                    logger.warning(worker_token.RENEW_SIGNED_OUT, status, run_id, ends_at)
            return worker_token._get_pause(worker_token.MINT_BACKOFF_MAX_SECONDS), True, expires_at
        if not is_queueable(exc):
            logger.warning(worker_token.RENEW_REFUSED, run_id, type(exc).__name__, exc, ends_at)
            return None, False, expires_at
        logger.debug("probe: the Ray workers' run token of run %s was not renewed (%s)", run_id, type(exc).__name__)
        return worker_token.RENEW_SECONDS, is_signed_out, expires_at
    renewed = minted.get("expires_at") if isinstance(minted, dict) else None
    return worker_token.RENEW_SECONDS, False, renewed or expires_at


#: What the renewals wait on: never set in a job (an Event, not `time.sleep`, which tests stub).
_STOP_RENEWING = threading.Event()


# -- the attempt that wrote a checkpoint, stamped inside it -------------------------------------------------------------
# Names, library defaults above all, collide across a team, and a fresh restart opens `<key>-r2` beside the
# checkpoints the first attempt left: only the checkpoint itself knows which attempt wrote it.

#: The stamp's file name inside a checkpoint folder (verl's and SkyRL's `global_step_N/`). It names the attempt
#: (`external_id`), never the run id.
CHECKPOINT_STAMP = "probe_run.json"
#: A key `open_run` minted (`make_unique_key`), by run id: an offline run's handle has no external_id.
OPENED_KEYS: dict[str, str] = {}
_WARNED_UNSTAMPABLE: set[str] = set()


def stamp_checkpoint(run: Any, folder: Any) -> None:
    """Write which attempt (its `external_id`) wrote the checkpoint in ``folder``, first thing on save; a joined run
    (the verl launcher's, SkyRL's entrypoint's) stamps the key its launcher opened it with. A handle with no key
    (a `probe exec` run, an offline run under a chosen name) or a write that fails removes any older stamp instead:
    this attempt overwrote that checkpoint. A folder that is not a local directory (`s3://...`) gets
    nothing. A resume from an unstamped checkpoint finds its run by name, or opens a new one for a library-default
    name or none. Never raises; a disabled run writes nothing."""
    if getattr(run, "disabled", False):
        return
    data = getattr(run, "data", None) or {}
    external_id = data.get("external_id") or OPENED_KEYS.get(str(getattr(run, "id", "")))
    folder = str(folder or "")
    if "://" in folder or not os.path.isdir(folder):
        if folder and isinstance(external_id, str) and external_id not in _WARNED_UNSTAMPABLE:
            _WARNED_UNSTAMPABLE.add(external_id)
            _diagnostics.warn(f"probe: checkpoints in {folder} cannot record their run; a resume from one "
                              "finds its run by name, or opens a new one for a library-default name or none.")
        return
    path = os.path.join(folder, CHECKPOINT_STAMP)
    if not isinstance(external_id, str) or not external_id:
        _remove_quietly(path)
        return
    partial = None
    try:
        handle, partial = tempfile.mkstemp(dir=folder, prefix=f".{CHECKPOINT_STAMP}.", suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump({"external_id": external_id}, stream)
        os.replace(partial, path)
    except OSError as exc:
        _remove_quietly(path)  # an older attempt's stamp in an overwritten folder would name the wrong run
        if partial is not None:
            _remove_quietly(partial)
        _diagnostics.warn(
            f"probe: could not stamp checkpoint {folder} with its run ({type(exc).__name__}: {exc}); "
            "a resume from it finds its run by name, or opens a new one for a library-default name or none."
        )


def _remove_quietly(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


def read_checkpoint_attempt(folder: str, base_key: str) -> str | None:
    """The `external_id` of the attempt that wrote the checkpoint in ``folder`` when it is this job's: ``base_key``
    itself, a unique key minted from it (`<key>@1a2b3c4d`), or a retry of either (`-r2`). None otherwise."""
    if "://" in str(folder):
        return None
    try:
        with open(os.path.join(folder, CHECKPOINT_STAMP), encoding="utf-8") as handle:
            stamp = json.load(handle)
    except (OSError, ValueError):
        return None
    external_id = stamp.get("external_id") if isinstance(stamp, dict) else None
    mine = re.compile(re.escape(base_key) + r"(?:@[0-9a-f]{8})?(?:-r[0-9]+)?")
    return external_id if isinstance(external_id, str) and mine.fullmatch(external_id) else None


def _is_unchosen(name: Any) -> bool:
    """No name, or one Probe or a library made up (`ComposedName`): it names nobody's job."""
    return not name or isinstance(name, ComposedName)


def make_unique_key(key: str) -> str:
    """A key nobody else has, for a fresh job whose run name is a library default or none
    (`verl:verl_examples/gsm8k@1a2b3c4d`)."""
    return f"{key}@{uuid.uuid4().hex[:8]}"
