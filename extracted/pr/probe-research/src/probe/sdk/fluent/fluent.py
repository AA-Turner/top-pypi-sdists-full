"""Module-level convenience: ``probe.init()`` / ``probe.log()`` / ``probe.finish()``.

W&B's defining ergonomic is that ``wandb.init()`` stashes a run somewhere global,
so ``wandb.log()`` works from anywhere without threading a handle down through
call frames. For a training script whose logging happens three libraries deep,
that is genuinely the right shape, and asking people to pass a ``run`` into code
they do not own is how instrumentation does not get added.

It is also W&B's worst failure mode. One process-wide global means two concurrent
runs clobber each other, a re-executed notebook cell logs into the previous run,
and a worker thread writes into whatever run some other thread started last.

So: the same ergonomic, with the binding in a :mod:`contextvars` variable backed
by a process default.

* :func:`init` sets both, so :func:`log` reaches the run from any thread — the
  common case, and what makes this a drop-in for the W&B shape (a plain
  contextvar would not: threads start with an empty context, so a DataLoader
  worker would silently find no run);
* an :func:`init` inside a thread, task, or block sets its own context too, and
  the context is consulted FIRST — so it shadows the default for that scope
  rather than replacing it everywhere. Two concurrent runs in one process stop
  being a silent-corruption bug and become a scoping question with an answer.

The process default is last-init-wins, matching W&B. If you genuinely run several
at once, scope them (or just use the explicit API, which has no ambient state at
all).

Nothing here is a second implementation: every function holds a real
:class:`~probe.sdk.client.client.Client` and :class:`~probe.sdk.run.run.Run` and forwards.
"""

from __future__ import annotations
import functools
import os
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .. import errors
from ..capture.code.hand_set import init_code
from ..client.client import Client
from ..keep_secrets import use_run_reason
from ..settings.read_only_seat import fetch_read_only_seat, make_seat_refusal
from ..settings.settings import Mode, env_run_id, resolve_mode
from ..run.context.context import FailureContext
from ..guard import (
    ATTACH_ARGUMENTS, SDK_GUARD, JoinAdvice, drop_attach_arguments, drop_bad_argument, drop_unknown_arguments,
    enter_guard, guard_function, leave_guard, mark_guarded, refuse_attach_arguments, stop_if_critical, stop_run,
)
from .config_args import RunConfigArgs
from .capture_exclusions import settle_capture_exclusions
from .git_args import GIT_ARGUMENTS, apply_git_arguments

if TYPE_CHECKING:

    from ..run.run import Run
    from ..run.metrics.timeline import TimelineEventHandle


def active_run() -> "Run | None":
    """The run bound for this context, or None.

    Named ``active_run`` and not ``probe.run``: ``probe.run`` is already the
    compatibility module for :mod:`probe.sdk.run`, and shadowing a module with a
    value is how import order becomes load-bearing."""
    found = _binding(required=False)
    return found.run if found else None


@mark_guarded
def init(
    *,
    client: Client | None = None,
    mode: str | None = None,
    reinit: str | bool | None = "default",
    require_recording: bool = False,
    **kw: Any,
) -> "Run":
    """Open a run and bind it as the active one. Returns the run.

    NEVER STOPS THE JOB for a Probe problem below the bar (`probe.sdk.guard`, D31): a refusal records the run
    offline with a warning naming `probe sync`, and anything else warns and binds a run that records nothing.
    It stops, before training starts, only for a CRITICAL one: no key or a refused key, no access, no project or
    one that does not exist, ``run_id=``/``id=``/``resume=`` (it opens a new run, never attaches by an argument), a
    client too old, or nowhere to save. ``PROBE_STRICT=1`` raises as before.
    ``require_recording=True`` raises instead of recording offline or nothing (a wrong API address,
    `InvalidEndpointError`, included, and ``PROBE_INIT_FALLBACK=offline`` too); a run that waits for an unreachable
    Probe still opens deferred. ``mode="offline"``/``"disabled"`` (or ``PROBE_MODE``) is asked for, so it wins (C3).

    Takes the same arguments as :meth:`~probe.sdk.client.client.Client.run`
    (``experiment``, ``question``, ``name``, ``project``, ``source``, ``tags``,
    ``notes``, …). Pass ``client=`` to reuse a configured one; otherwise a
    :class:`~probe.sdk.client.client.Client` is built from env / the stored login and
    closed by :func:`finish`.

    The returned run is an ordinary handle, so ``with probe.init(...) as run:``
    works and closes on the way out.

    ATTACHES INSTEAD OF CREATING when ``PROBE_RUN_ID`` is in the environment
    (0205). This is the wandb.init() shape: a launcher opens the run and exports
    the id, the job inside reads it and joins that run. Before this, the launcher
    exported ``PROBE_RUN_ID`` and nothing on earth read it, so ``probe exec``
    around a script that also called ``probe.init()`` produced TWO runs -- one
    wrapped with an exit code and no curves, one owned with curves and no exit
    code -- and neither was the run anyone meant. ``notes=`` (like ``name=``) applies only when
    this call creates the run; a joined run ignores it with a warning, so every rank or relaunch
    leaves a person's notes alone.

    RECORDS WHAT THE RUN READS AND WRITES (lineage): every file this process
    opens for reading is noted with its hash and sent at ``finish()``, so the
    server can link this run to the run that wrote those bytes; every file it
    writes that is still there at ``finish()`` is sent with its final hash, so
    a later reader can be linked to THIS run. Python workers the process
    starts by spawn or forkserver (a DataLoader's, a Pool's, a ``python``
    subprocess) are recorded into the run too while it is the only run open
    here; the environment that binds them is restored at ``finish()``, and a
    persistent worker follows the process to its next run. Paths and hashes
    only, never contents. Opt out of both with ``capture_reads=False`` or
    ``PROBE_CAPTURE_READS=0``; of writes alone with ``capture_outputs=False``,
    ``PROBE_CAPTURE_OUTPUTS=0`` or ``PROBE_CAPTURE_WRITES=0``
    (:mod:`probe.sdk.capture.lineage`).

    RETRIES FOR UP TO ``PROBE_INIT_TIMEOUT_SEC`` (default 90 s) when the API is
    unreachable or failing (plan 2.5, D9). ``0`` keeps the old
    few-quick-retries behaviour. A run create whose answer was lost is sent
    again only where the server replays it (``creation_key``), never twice.
    When Probe still has not answered (unreachable, a 5xx, 408 or 429), the run
    opens DEFERRED (outbox T9.8): ``run.id`` is ``local:<key>``, everything it
    records waits in the outbox, and the outbox creates it and sends the rest
    once Probe answers (``run.landed_id`` is then its id). It still raises for
    a refusal, a create that landed, an `on_conflict` only the server can
    settle, or a join of ``PROBE_RUN_ID``.

    ``config_file=`` (or ``PROBE_CONFIG_FILE``): a YAML, JSON or TOML file (at most 1 MiB) whose values
    become the run's config, ``config=`` keys winning; its text is kept on the run, secrets scrubbed.
    ``config_inputs={"inputs.model": "init", "inputs.datasets.*": "train"}`` (or ``PROBE_CONFIG_INPUTS``
    as JSON): the config lines that name the run's inputs, linked when the run starts (``*`` is any key
    at one level). Neither ever raises: what failed is in the launch block and ``probe run check``.

    ``repo=``, ``commit=`` and ``path=`` (or ``PROBE_GIT_REPO``, ``PROBE_GIT_COMMIT``, ``PROBE_GIT_PATH``, set in
    an image): where this code is in git when the folder it runs in is a copy with no git. The files' hashes are
    compared with that commit once the run is open.

    ``mode=`` (or ``PROBE_MODE``): ``"online"`` (default); ``"disabled"``,
    which returns a :class:`~probe.sdk.run.disabled.DisabledRun` that records
    nothing and touches neither the network nor the disk; or ``"offline"``
    (plan 2.12), which records the run with NO network call into a queue of its
    own for ``probe sync`` to deliver later (:mod:`probe.sdk.delivery.offline`).
    ``PROBE_INIT_FALLBACK=offline`` goes offline when an online init runs out
    of its budget, instead of opening deferred.

    A SECOND ``init()`` while a run is open in this scope (this thread, or this
    task's context) does what ``reinit`` says, with W&B's values:

    * ``"finish_previous"`` (the default, and ``True``): close the open run
      ``completed`` -- the whole close takes at most 10 s, then whatever is
      left is queued with the close behind it -- and open the new one.
      Before, the first run was simply abandoned: nothing closed it and the
      reaper called it ``crashed``, and while both were open neither swept
      its outputs. Another thread's ``probe.log()`` meanwhile waits for the
      new run, for at most 10 s after the old one is let go, then drops its
      rows with one warning until the new run opens.
    * ``"return_previous"`` (``False``): return the open run; the arguments are
      ignored, with a warning.
    * ``"create_new"``: open another run and leave the first open and bound;
      the new one is returned but not bound, so ``probe.log()`` still reaches
      the first. Closing its handle releases the client built for it, and it
      is closed at exit if nothing closed it before.

    A run joined through ``PROBE_RUN_ID`` is never closed this way: its
    launcher owns it, so a second ``init()`` returns it. Only a run THIS scope
    opened is "previous": an ``init()`` in a worker thread, an asyncio task,
    ``asyncio.to_thread`` or a forked child opens its own run beside the one
    it can see.

    Differences from W&B: there ``reinit`` is process-wide, its script default
    is ``return_previous``, and ``finish_previous`` finishes every active run,
    ``create_new`` ones included. Here the default is ``finish_previous``
    (D16), each choice acts on the caller's own scope, and ``create_new`` runs
    close with their handle or at exit."""
    before = _find_open_here()  # this thread's run, on which a failure here counts (never another thread's)
    # Guarded inline, so a warning's stacklevel inside still reaches the script's line.
    token = enter_guard("probe.init")
    required = is_recording_required.set(bool(require_recording))
    code_before = init_code.set(None)
    try:
        kept = None
        if any(name in kw for name in ATTACH_ARGUMENTS) and _get_mode(mode, client) is not Mode.DISABLED:
            kept = _settle_attach_arguments(client, _get_mode(mode, client), reinit, kw)
        if token is not None and _get_mode(mode, client) is not Mode.DISABLED:
            # An argument Probe does not take is dropped with a warning naming it; the run records (Revision 5).
            dropped = drop_unknown_arguments("probe.init", kw, _get_init_arguments())
            # Read once, before any retry: an iterator is spent by its first read (finding 5).
            settle_capture_exclusions(kw, dropped)
        given = dict(kw)
        while True:
            kw = dict(given)  # each try starts from what the script passed (this body pops what it reads)
            try:
                run_mode = _get_mode(mode, client)
                if run_mode is Mode.ONLINE and _names_offline_run():
                    # An offline `execute()` hands its child its `local:<key>` id: a run only this
                    # machine's queue holds, so the child joins it offline (no server knows it yet).
                    run_mode = Mode.OFFLINE
                reinit_mode = _reinit_mode(reinit)
                # `config_file=` / `config_inputs=` (or PROBE_CONFIG_FILE / PROBE_CONFIG_INPUTS): the file's values
                # join `config=` before the run opens; once open, the file is kept and the named lines linked.
                # `keep_secrets=` covers this run only: its config file and its opening, never the run closed before it.
                asked_keep = kw.get("keep_secrets")
                with use_run_reason(asked_keep):
                    run_config = RunConfigArgs() if run_mode is Mode.DISABLED else RunConfigArgs.load_from(kw)
                kw.pop("config_file", None)
                kw.pop("config_inputs", None)
                git_arguments = apply_git_arguments(kw, should_raise=token is None)
                if run_mode is not Mode.DISABLED:
                    # This process does a run's work from here on, offline too: what it
                    # writes is the run's, never its agent being active (R41).
                    from .. import agent_session as _agent_session

                    _agent_session.mark_run_process()
                if run_mode is Mode.OFFLINE:
                    # Replacing an open run follows `reinit`, as for every other mode.
                    return _replace_previous(
                        reinit_mode,
                        {**kw, **git_arguments, "client": client},
                        lambda: _open_kept(
                            asked_keep, run_config, lambda: _init_offline(kw, reinit_mode=reinit_mode)
                        ),
                        kept=kept,
                    )
                if run_mode is Mode.DISABLED:
                    # Replacing an open run follows `reinit` too: a disabled run bound
                    # over an online one left that one open for the reaper (review of
                    # #2016). Its arguments are all ignored, so all are named if unused.
                    return _replace_previous(
                        reinit_mode,
                        {**kw, **git_arguments, "client": client},
                        lambda: _init_disabled(kw, bind=reinit_mode != "create_new"),
                    )
                # Read capture (lineage): on by default for the run a script opens itself,
                # since this process IS the run's work. Popped before the attach check,
                # which names every other kwarg it has to ignore.
                capture_reads = kw.pop("capture_reads", None)
                # A researcher's run, created or attached: the scrubber may cache (plan
                # (k); off in every multi-tenant process, see redaction.py).
                from .. import redaction as _redaction

                _redaction.enable_scrub_cache()
                outputs = kw.pop("outputs", None)
                capture_outputs = kw.pop("capture_outputs", None)
                # `.probeignore` patterns (plan (n)): they apply to an attached run's
                # capture too, so they are popped before the attach check drops extras.
                ignore = kw.pop("ignore", None)
                if ignore is not None:
                    from ..recording_rules import recording_rules as _ignore

                    try:
                        ignore = _ignore.normalize(ignore)
                    except ValueError as exc:
                        raise errors.BadArgument(str(exc), argument="ignore") from None
                return _replace_previous(
                    reinit_mode,
                    {
                        **kw,
                        **git_arguments,
                        "client": client,
                        "capture_reads": capture_reads,
                        "outputs": outputs,
                        "capture_outputs": capture_outputs,
                        "ignore": ignore,
                    },
                    lambda: _open_kept(asked_keep, run_config, lambda: _open_and_bind(
                        client, reinit_mode, kw, capture_reads, outputs, capture_outputs, ignore,
                    )),
                    kept=kept,
                )
            except errors.CannotJoinRun as exc:
                # PROBE_RUN_ID names a run this machine cannot join: a new run, online else offline (Revision 5).
                if token is None or not _start_new_run_instead(exc):
                    raise
            except errors.BadArgument as exc:
                # A value Probe cannot use, refused before anything was sent: dropped with a warning, init again.
                held = {**given, "reinit": reinit}
                if token is None or not drop_bad_argument("probe.init", held, exc):
                    raise
                reinit = held.pop("reinit", "default")
                given = held
    except Exception as exc:  # noqa: BLE001 -- the ladder ran inside the opener; this is what is left (D32)
        stop_if_critical(exc)  # inside an adapter's guard too, which judges mid-run (finding 1)
        if require_recording:
            stop_run(exc)  # opted in: a run that records offline or nothing raises instead (C3)
            raise
        if token is None or not SDK_GUARD.should_swallow(exc, is_creating=True):
            raise
        SDK_GUARD.record_failure("probe.init", exc, run=_get_scope_run(before), stacklevel=3)
        return _keep_or_record_nothing(reinit, kw)
    finally:
        init_code.reset(code_before)
        is_recording_required.reset(required)
        leave_guard(token)


def _get_mode(mode: str | None, client: Client | None) -> Mode:
    """`resolve_mode` for the key this run sends with: a passed client's own, else the one the process finds. The
    server is asked first where that key is marked read-only: a new run says what the seat is now. Raises for one
    that ``require_recording``, unless the script asked for ``disabled`` itself."""
    key = getattr(client, "_seat_key", None)
    if resolve_mode(mode, token="") is Mode.DISABLED:
        return Mode.DISABLED
    seat = fetch_read_only_seat(key)
    if seat is not None and is_recording_required.get():
        raise make_seat_refusal(seat)
    return resolve_mode(mode, token=key)


def _settle_attach_arguments(client: Client | None, mode: Mode, reinit: Any, kw: dict) -> Any:
    """Refuse the attach arguments in ``kw`` if this init is set to create a run, else drop them with a warning.
    Decided once, before any request. The binding of the open run this init hands back, if it is one that does."""
    try:
        reinit_mode = _reinit_mode(reinit)
    except errors.BadArgument:
        reinit_mode = _reinit_mode("default")  # what init falls back to
    previous = _previous_in_scope(should_retire=False)
    if _is_previous_returned(previous, reinit_mode):
        drop_attach_arguments("probe.init", kw)
        return previous
    # Offline, the opener reads the environment only: a client's own run token joins nothing there.
    joins = bool(env_run_id()) if mode is Mode.OFFLINE else _has_run_to_join(client)
    if not joins and not has_unjoined_run():
        advice = JoinAdvice.OFFLINE if mode is Mode.OFFLINE else JoinAdvice.ONLINE
        refuse_attach_arguments("probe.init", kw, advice)
    drop_attach_arguments("probe.init", kw)
    return None


def _start_new_run_instead(exc: errors.CannotJoinRun) -> bool:
    """Whether init opens a new run in place of the one `PROBE_RUN_ID` names, which it could not join: the variable is
    unset for this process (its workers would fail the same join) with one warning saying so. False under
    `PROBE_STRICT=1`, under a per-run token (no new run can be made with it) or with nothing left to unset."""
    from ..guard import is_strict

    named = os.environ.get("PROBE_RUN_ID", "").strip()
    if is_strict() or not named or not exc.can_open_another:
        return False
    mark_unjoined_run()
    for name in ("PROBE_RUN_ID", "PROBE_RUN_EPOCH"):
        os.environ.pop(name, None)
    from ...foundation.safe_warn import safe_warn

    safe_warn.warn(
        f"probe: {exc}; this job opens a new run instead (online, else offline) and PROBE_RUN_ID is unset for it. "
        "If the launcher's run was meant, join it from the machine that can reach it.",
        stacklevel=3,
    )
    return True


def _get_scope_run(binding: Any) -> Any:
    """``binding``'s run when this thread bound it and it is open, else None."""
    if binding is None or binding.closed or binding.owner[:2] != _bindings._here()[:2]:
        return None
    return binding.run


def _keep_or_record_nothing(reinit: Any, kw: dict) -> "Run":
    """What a failed init returns (D32: one handle, one binding): the open run bound now in this scope, if any (this
    init's, or the one it was replacing), else a run that records nothing, bound so `probe.log()` and `finish()` still
    work. Never another thread's run (finding 6)."""
    try:
        is_unbound = _reinit_mode(reinit) == "create_new"
    except Exception:  # noqa: BLE001 -- a bad `reinit` is the failure being recovered from
        is_unbound = False
    found = None if is_unbound else _find_open_here()
    if found is not None:
        return found.run
    return _init_disabled({"name": kw.get("name")}, bind=not is_unbound)


def _find_open_here() -> Any:
    """The open binding this thread bound: its context's, else the process default (a notebook's later cells reach a
    run a top-level-await cell opened only through it, as `_open_binding` allows). Never another thread's run."""
    here = _bindings._here()[:2]
    for found in (_bindings._current.get(), _bindings._process_default):
        # The owner check: a context copied from another thread (`asyncio.to_thread`), or a worker's default.
        if found is not None and found.owner[:2] == here and not found.closed and (
            getattr(found.run, "_closed_status", None) is None
        ):
            return found
    return None


@functools.lru_cache(maxsize=1)
def _get_init_arguments() -> frozenset[str]:
    """Every keyword `probe.init()` takes: `Client.run`'s and the create's, an offline run's, and its config file's."""
    import inspect

    from ..client.client import Client as _Client  # the class itself: a test may replace this module's `Client`
    from ..delivery.offline import offline as _offline

    taken = {*inspect.signature(_Client.run).parameters, *inspect.signature(_Client.create_run).parameters}
    taken |= {*_offline._CREATE_FIELDS, *_offline._HOME_FIELDS, *_offline._SKIPPED_FIELDS}
    taken |= {"config_file", "config_inputs", *GIT_ARGUMENTS}
    return frozenset(taken - {"self", "run_kw", "experiment_id", "project_id"})


def _open_kept(why: "str | None", run_config: RunConfigArgs, open_run: Callable[[], "Run"]) -> "Run":
    """``open_run()`` with the new run's text kept for ``why`` (or `PROBE_KEEP_SECRETS`), then its config file."""
    with use_run_reason(why):
        return _start_run_config(run_config, open_run())


def _start_run_config(run_config: RunConfigArgs, run: "Run") -> "Run":
    """The run just opened, after its config file and inputs are set going (never waited for)."""
    run_config.start(run)
    return run


def _names_offline_run() -> bool:
    named = os.environ.get("PROBE_RUN_ID", "").strip()
    if not named:
        return False
    from ..delivery.offline import LOCAL_PREFIX

    return named.startswith(LOCAL_PREFIX)


@guard_function("probe.finish", run_of=lambda *_args, **_kw: _get_bound_run())
def finish(status: str | None = None, **kw: Any):
    """Close the active run, flush its spool, and release the client init built. ``status``
    defaults to ``completed``; ``exit_code=`` maps as `Run.finish` maps it.

    A no-op when nothing is active, so calling it twice (or in a ``finally``
    beside a ``with``) is safe."""
    binding = _binding(required=False)
    if binding is None:
        return None
    result = None
    try:
        # Only a status the caller named: each run kind keeps its own default (an offline run's).
        result = binding.run.finish(**kw) if status is None else binding.run.finish(status, **kw)
        return result
    finally:
        # NB: disarming lives in Run.finish, not here. This wrapper is only one
        # of the paths that close a run -- `with probe.init(...) as run:` goes
        # through Run.__exit__ -> Run.finish and never reaches this function, so
        # a breadcrumb disarmed only here stayed armed for the ergonomic the
        # docs actually advertise.
        #
        # A close still running on this same thread (a signal handler calling
        # probe.finish() mid-close) is using the client: releasing it here
        # made that close's terminal write fail. The running close's caller
        # releases it.
        if not (isinstance(result, dict) and result.get("finish_in_progress")):
            _release(binding)


# -- forwarding surface --------------------------------------------------------
# Deliberately small. These are the calls that happen deep inside a training loop
# where threading a handle through is the actual friction; anything rarer is one
# `probe.active_run().<verb>()` away and does not need ambient state.
@guard_function("probe.log", run_of=lambda *_args, **_kw: _get_bound_run())
def log(metrics: dict[str, Any], **kw: Any):
    """Append metric points to the active run. See :meth:`probe.sdk.run.run.Run.log`."""
    try:
        binding = _binding()
    except _ReinitStillOpening:
        _drop_during_reinit("log")
        return None
    return binding.run.log(metrics, **kw)


@guard_function("probe.expect", run_of=lambda *_args, **_kw: _get_bound_run())
def expect(ranges: dict[str, Any], **kw: Any):
    """Declare where metrics should stay; Probe emails you when one leaves.

    ::

        probe.init(project="my-project")
        probe.expect({"val/acc": (0.5, 1.0), "train/loss": (None, 20)})

    Optional, and it never raises into your script: with no active run it
    warns and does nothing. See :meth:`probe.sdk.run.run.Run.expect`."""
    binding = _binding(required=False)
    if binding is None:
        from ...foundation.safe_warn import safe_warn

        safe_warn.warn("probe.expect: no active run, nothing recorded -- call probe.init() first")
        return None
    return binding.run.expect(ranges, **kw)


@guard_function("probe.update_config", run_of=lambda *_args, **_kw: _get_bound_run())
def update_config(values: Any, **kw: Any):
    """Merge ``values`` into the active run's config (plan (c)): shallow, new
    wins. See :meth:`probe.sdk.run.run.Run.update_config`."""
    return _binding().run.update_config(values, **kw)


@guard_function("probe.log_hw", run_of=lambda *_args, **_kw: _get_bound_run())
def log_hw(metrics: dict[str, Any], **kw: Any):
    """Hardware metrics with dimensions. See :meth:`probe.sdk.run.run.Run.log_hw`."""
    try:
        binding = _binding()
    except _ReinitStillOpening:
        _drop_during_reinit("log_hw")
        return None
    return binding.run.log_hw(metrics, **kw)


@guard_function("probe.log_artifact", run_of=lambda *_args, **_kw: _get_bound_run())
def log_artifact(name: str, **kw: Any):
    """Record an artifact on the active run. See :meth:`probe.sdk.run.run.Run.log_artifact`."""
    try:
        binding = _binding()
    except _ReinitStillOpening:
        _drop_during_reinit("log_artifact")
        return None
    return binding.run.log_artifact(name, **kw)


@guard_function("probe.timeline_event", fallback=lambda *_args, **_kw: _make_disabled_event(), run_of=lambda *_args, **_kw: _get_bound_run())
def timeline_event(event_type: str, **kw: Any) -> "TimelineEventHandle":
    """Open a timeline event on the active run. See :meth:`probe.sdk.run.run.Run.timeline_event` — the
    returned handle is a context manager."""
    return _binding().run.timeline_event(event_type, **kw)


@guard_function("probe.context", fallback=lambda **_ids: FailureContext(None, {}))
def context(**ids: Any) -> FailureContext:
    """Name the batch/sample the block is processing, for crash reports ONLY::

        for epoch in range(epochs):
            for i, batch in enumerate(loader):
                with probe.context(batch_id=i, epoch=epoch):   # or sample_id= / task_id=
                    train_step(batch)   # its probe.log() calls are unchanged

    A crash inside the block reaches the crash email as ``Batch: 17`` /
    ``Epoch: 3``; metrics logged inside are sent exactly as they would be
    outside it (unlike ``run.unit(labels=...)``, which would stop the curve
    plotting). See :meth:`probe.sdk.run.run.Run.context` for the keys.

    Unlike the other forwarders this one never raises: with no active run it
    is a no-op context manager, so it is safe in library code that may or may
    not run under ``probe.init()``."""
    found = _binding(required=False)
    return FailureContext(getattr(found.run, "id", None) if found is not None else None, ids)
def _get_bound_run() -> "Run | None":
    """The run bound here, without waiting for a reinit: the one a guarded call's failure counts on."""
    found = _open_binding()
    return found.run if found is not None else None


def _make_disabled_event() -> Any:
    from ..run.disabled import DisabledTimelineEvent

    return DisabledTimelineEvent()


from probe.sdk.fluent import bindings as _bindings  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.attach import _has_run_to_join, has_unjoined_run, mark_unjoined_run  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.bindings import _init_disabled, _open_binding, _previous_in_scope, _release  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.reinit import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    _ReinitStillOpening,
    _binding,
    _drop_during_reinit,
    _is_previous_returned,
    _reinit_mode,
    _replace_previous,
)
from probe.sdk.fluent.run_openers.offline import _init_offline  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.run_openers.online import _open_and_bind, is_recording_required  # noqa: E402 -- pieces need each other; the front door loads this one first
