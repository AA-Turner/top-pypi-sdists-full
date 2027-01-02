"""Open or attach the run through the client and bind it, falling back offline when PROBE_INIT_FALLBACK=offline and the API failed."""

from __future__ import annotations
from contextvars import ContextVar
import os
import sys
from typing import TYPE_CHECKING, Any

from ... import errors
from ...client.client import Client
from ...client import open_past_held_home
from ...missing_text import NamedKind, TextField, say_missing_text
from ...settings.settings import init_timeout_seconds
from ...delivery.transport.deadlines import patience

if TYPE_CHECKING:

    from ...run.run import Run

#: `probe.init(require_recording=True)` is opening a run here: a failure the ladder would record offline raises (C3).
is_recording_required: ContextVar[bool] = ContextVar("probe_init_recording_required", default=False)


def _open_and_bind(
    client: "Client | None",
    reinit_mode: str,
    kw: dict,
    capture_reads: Any,
    outputs: Any,
    capture_outputs: Any,
    ignore: Any = None,
) -> "Run":
    """Open (or attach) the run and bind it -- :func:`init` after the reinit
    decision."""
    # The caller's error, if init runs inside its `except`: the offline fallback below opens the
    # run inside init's own `except`, where `sys.exc_info()` names the API failure instead.
    caller_in_flight = sys.exc_info()[1]
    kw = {name: value for name, value in kw.items() if name != "keep_secrets"}  # on already (`init`)
    owned: Client | None = None
    if client is None:
        client = Client()
        owned = client
    # What a create left for the offline fallback. A client passed in may carry
    # one from an EARLIER init; this init must never replay it.
    client._last_run_create = None
    try:
        # ONE budget for opening the run, attach or create (plan 2.5): the API
        # being down for a minute is not a reason to kill the training job.
        # Capture after the run is open is carved out (`without_patience`).
        with patience(init_timeout_seconds()):
            joined = _attach_or_say_why_not(client, kw)
            attached = joined is not None
            run = joined[0] if joined is not None else None
            if joined is not None:
                # Applying the script's choices is no part of joining: a failure warns, on the joined run (finding 9).
                _set_up(None, run, "the script's choices for the run it joined", joined[1])
            if not attached:
                run = open_past_held_home(
                    client,
                    lambda: client.run(outputs=outputs, capture_outputs=capture_outputs, ignore=ignore, **kw),
                    lambda waits_for: _init_offline(
                        kw, sent=None, reinit_mode=reinit_mode, deferred_client=client, waits_for=waits_for,
                        capture={"capture_reads": capture_reads, "capture_outputs": capture_outputs,
                                 "ignore": ignore}),
                )
        if getattr(run, "is_deferred", False):
            # Deferred behind its home's create held in this outbox (`runs.settle_held_home`); `_init_offline` bound it.
            if owned is not None:
                owned.close()
            if caller_in_flight is not None:
                from ...diagnostics import mark_run_opened_during

                mark_run_opened_during(run, in_flight=caller_in_flight)
            return run
    except BaseException as exc:
        # A failed init must not leak the transport (and its heartbeat threads)
        # that only exists because init built it.
        if owned is not None:
            owned.close()
        recovered = _recover_open(
            exc, kw, client, reinit_mode=reinit_mode,
            capture={"capture_reads": capture_reads, "capture_outputs": capture_outputs, "ignore": ignore},
        )
        if recovered is None:
            raise
        if caller_in_flight is not None:
            from ...diagnostics import mark_run_opened_during

            mark_run_opened_during(recovered, in_flight=caller_in_flight)
        return recovered
    if attached:
        _set_up(owned, run, "the capture of the run it joined", _join_capture, run, ignore, outputs, capture_outputs)
    binding = _Binding(run=run, close_client=owned, attached=attached)
    _bind_new(binding, reinit_mode)
    try:
        _set_up_bound(run, capture_reads, capture_outputs, is_attached=attached)
    except BaseException:
        # Raised anyway (Ctrl-C, `PROBE_STRICT=1`): the run this init bound is let go with its client (finding 15).
        from ..bindings import _release_quietly

        _release_quietly(binding)
        raise
    return run


def _set_up_bound(run: "Run", capture_reads: Any, capture_outputs: Any, *, is_attached: bool = False) -> None:
    """The setup of a run that is open and bound: a step that fails warns, and the run stays (D32)."""
    _set_up(None, run, "the run's exit hooks", _install_exit_hooks)
    if not is_attached:
        say_missing_text(NamedKind.RUN, run.data, only=TextField.NAME)
    _set_up(None, run, "the run's SIGTERM flush", _install_sigterm_flush)
    _set_up(None, run, "the run's Ray trial exit", _arm_ray_trial_exit, run)
    # Logging to W&B too: name that W&B run here, so an import or attachment later fills this run (plan A.5).
    from .wandb_link import link_active_wandb_run

    _set_up(None, run, "the run's W&B link", link_active_wandb_run, run)
    # What this process reads becomes the run's inputs (lineage). Never a
    # gate: a failure to start warns and the run goes on unrecorded.
    try:
        from ...capture import lineage as _inputs

        if _inputs.start(
            run.id,
            capture_reads=capture_reads,
            capture_outputs=capture_outputs,
            client=run._client,
            ignore=run._ignore_rules(),
        ):
            # Python workers this process spawns (spawn/forkserver) record
            # into the run too, while it is the only one recording here (F5).
            _inputs.bind_workers(run.id)
            _inputs.start_recovery(run._client)
    except Exception:  # noqa: BLE001
        pass
    # Arm the hard-exit breadcrumb, and sweep whatever earlier processes left
    # behind. Both are best-effort and both are deliberately on the init path:
    # a run opening is the one moment we know a client, a journal and a run id
    # are all in hand, and a crash-looping job re-enters here every restart --
    # which is precisely when its predecessor's breadcrumb needs collecting.
    #
    # Under the SAME BaseException guard as the run creation above: diagnostics
    # swallows Exception but not KeyboardInterrupt, and an escape here would
    # leak the transport and its heartbeat threads that only exist because init
    # built them.
    from ... import diagnostics

    _set_up(None, run, "the run's crash breadcrumb", _setup_breadcrumb, diagnostics, run)


def _join_capture(run: "Run", ignore: Any, outputs: Any, capture_outputs: Any) -> None:
    """Joining a run a launcher opened. On this host the launcher captures (unless we write elsewhere); on another
    machine -- a forwarded Modal secret, `sbatch --export` -- only we can."""
    if _nonzero_global_rank() is not None:
        # Interim rule until per-writer leases (plan 2.8): every rank of
        # a distributed job attaches to the SAME run, so whichever rank
        # exited first closed it for all of them, and a later rank's
        # `completed` overwrote an earlier one's `failed`. Rank 0 (and
        # the launcher that opened the run) own the verdict; this rank
        # still delivers everything it logged, and its crash evidence.
        # First, so a capture failing below never leaves this rank owning it.
        run._sends_terminal_status = False
    run._set_ignore(ignore)
    # A launcher on this host collects our reads and sweeps our folder
    # with ITS rules: hand it ours (and say what code capture misses).
    run._hand_ignore_to_launcher()
    run._start_capture(outputs=outputs, capture_outputs=capture_outputs)


def _setup_breadcrumb(diagnostics: Any, run: "Run") -> None:
    diagnostics.sweep(run._client)
    diagnostics.arm(run._client, run.id, write_epoch=getattr(run, "write_epoch", None))


def _set_up(owned: "Client | None", run: "Run", what: str, step: Any, *args: Any) -> None:
    """One setup step of a run that opened: a Probe failure warns, is counted on the run, and the run stays open and
    bound (D32). What is raised anyway (Ctrl-C, `PROBE_STRICT=1`) must not leak the transport init built (``owned``,
    before the run is bound; once bound, its binding is let go with it)."""
    from ...guard import SDK_GUARD

    try:
        step(*args)
    except Exception as exc:  # noqa: BLE001 -- fail open: setup is never a reason to stop training
        if SDK_GUARD.should_swallow(exc):  # the run exists by now: nothing here is creating it
            SDK_GUARD.record_failure(what, exc, run=run)
            return
        if owned is not None:
            owned.close()
        raise
    except BaseException:
        if owned is not None:
            owned.close()
        raise


def _attach_or_say_why_not(client: "Client", kw: dict) -> "tuple[Run, Any] | None":
    """The run `PROBE_RUN_ID` names, joined, and what applies the script's choices to it (None when none is named).
    Probe refusing that join (no such run, a per-run token for another) raises `errors.CannotJoinRun`, so
    `probe.init()` opens a new run instead (Revision 5), except under a per-run token, which records one run only:
    nothing is opened, and nothing written to the token's run in place of the one named. A problem with the key, its
    access or the client, or Probe not answering, raises as it was."""
    from ...guard import is_strict
    from ...delivery.sender.resend_rule import is_queueable
    from ..attach import _is_run_token

    try:
        return _join_from_env(client, kw)
    except errors.RosError as exc:
        critical = (errors.AuthError, errors.ScopeError, errors.ClientTooOldError)
        # A wrong API address (C3) under `require_recording=True` raises as itself, never hidden as a join refusal;
        # by default init opens a run of its own, which records offline with the address's own warning.
        required = is_recording_required.get() and isinstance(exc, errors.InvalidEndpointError)
        if is_strict() or required or isinstance(exc, (*critical, errors.BadArgument)) or is_queueable(exc):
            raise  # `BadArgument`: init drops that argument and joins again
        named = os.environ.get("PROBE_RUN_ID", "").strip() or "the run its per-run PROBE_TOKEN records"
        raise errors.CannotJoinRun(
            f"PROBE_RUN_ID={named} could not be joined ({type(exc).__name__}: {exc})",
            can_open_another=not _is_run_token(client),
        ) from exc


def _recover_open(exc: BaseException, kw: dict, client: Any, *, reinit_mode: str, capture: dict) -> "Run | None":
    """`probe.init()`'s ladder, at the step that failed (D32): a CRITICAL problem stops; Probe unreachable opens the
    run deferred (or offline under `PROBE_INIT_FALLBACK=offline`); any other refusal records it offline, with a
    warning naming the queue and `probe sync`; an offline queue that cannot be written stops. None: init raises."""
    from ...guard import find_critical, stop_run

    if not isinstance(exc, Exception) or isinstance(exc, MemoryError):
        return None
    if find_critical(exc, is_creating=True) is not None:
        stop_run(exc)
        return None
    if isinstance(exc, errors.ConflictError) and kw.get("on_conflict") == "error":
        stop_run(exc)  # the caller asked for the bare 409: its contract, not a Probe problem (finding 19)
        return None
    if (refused := _find_refused_argument(exc, kw, client)) is not None:
        raise refused from exc  # init drops it and opens the run again
    try:
        return _try_fallbacks(exc, kw, client, reinit_mode=reinit_mode, capture=capture)
    except errors.ProbeCannotRecord as unwritable:  # decided at the queue's own write (finding 10)
        raise stop_run(errors.ProbeCannotRecord(
            f"probe: Probe could not open this run ({type(exc).__name__}: {exc}), and {unwritable}"
        )) from exc


def _find_refused_argument(exc: Exception, kw: dict, client: Any) -> errors.BadArgument | None:
    """The argument of ``kw`` that Probe's answer to the run's create names as one it cannot store (a 422's ``loc``):
    nothing was created, so the run can open without it. None for any other refusal."""
    sent = getattr(client, "_last_run_create", None)
    if exc.__class__ is not errors.ValidationError or not (isinstance(sent, dict) and sent.get("refused")):
        return None
    for problem in exc.detail if isinstance(exc.detail, list) else ():
        where = problem.get("loc") if isinstance(problem, dict) else None
        if isinstance(where, (list, tuple)) and len(where) > 1 and where[0] == "body" and kw.get(where[1]) is not None:
            return errors.BadArgument(f"Probe cannot store it: {problem.get('msg')}", argument=str(where[1]))
    return None


def _try_fallbacks(exc: Exception, kw: dict, client: Any, *, reinit_mode: str, capture: dict) -> "Run | None":
    from ...guard import is_strict

    sent = getattr(client, "_last_run_create", None)
    settings = getattr(client, "settings", None)
    if _is_reopen_unknown(exc, sent):
        # First, before any offline path (`PROBE_INIT_FALLBACK=offline` too): as `is_deferrable` (finding 7).
        if not is_strict():
            from ....foundation.safe_warn import safe_warn

            safe_warn.warn(
                f"probe: Probe answered this run's create and then got no answer to reopening the run it named "
                f"({type(exc).__name__}: {exc}): whether it reopened is unknown, so it is not recorded offline (that "
                "could be a second run). Check the run with `probe run get`."
            )
        return None
    if _falls_back_offline(exc) and not is_recording_required.get():
        line = errors.get_retired_line(exc)
        run = _fall_back_offline(kw, sent, settings, reinit_mode=reinit_mode, capture=capture,
                                 why=line and f"{line} (PROBE_INIT_FALLBACK=offline)")
        if run is not None:
            return run
    elif _should_defer_create(exc, client):
        run = _defer_create(kw, client, reinit_mode=reinit_mode, capture=capture, failure=exc)
        if run is not None:
            return run
    if is_strict() or is_recording_required.get():
        return None  # raise as before; `require_recording=True` opted in to that (C3)
    if isinstance(exc, (errors.WaitsInOutbox, errors.HeldInDaemonOutbox, errors.CreateRefused)):
        # Its home's create is pending in an outbox here (an offline run would make it twice), or Probe refused that
        # create (an offline run would reach whoever holds the slug): never recorded offline (finding 19).
        return None
    if not isinstance(exc, errors.RosError) or isinstance(exc, (errors.BadArgument, errors.CannotJoinRun)):
        # A bug in Probe's own code is no refusal (init warns and records nothing); an argument Probe cannot use goes
        # back to init, which drops it with a warning and opens the run again without it, and so does a run named by
        # PROBE_RUN_ID that cannot be joined: init opens a new one (Revision 5).
        return None
    why = f"Probe refused this run ({type(exc).__name__}: {exc})"
    if isinstance(exc, errors.InvalidEndpointError) and exc.suggested_url is None:
        why = str(exc)  # Probe's own API behind a page (C3): the address is right, `probe sync` delivers it as is
    elif isinstance(exc, errors.InvalidEndpointError):
        # No refusal: its own sentence names the address and the right one (C3). The queue records that address, so
        # `probe sync` asks for --allow-mismatch once it is fixed.
        why = (f"{exc} Once it is fixed, `probe sync <its folder> --allow-mismatch` delivers this run: it was "
               "recorded against the wrong address")
    return _fall_back_offline(kw, sent, settings, reinit_mode=reinit_mode, capture=capture, why=why)


def _is_reopen_unknown(exc: BaseException, sent: Any) -> bool:
    """Probe refused this init's create (a 409 the client then resumed or rewound) and the request after it left and
    got no answer: the run may have reopened, so neither an offline nor a deferred copy may be made (finding 7). One
    that never got past connect reopened nothing."""
    from ...delivery.transport.failures import outcome_unknown

    return isinstance(sent, dict) and bool(sent.get("refused")) and outcome_unknown(exc)


def _falls_back_offline(exc: BaseException) -> bool:
    """`PROBE_INIT_FALLBACK=offline` and the API, not the request, failed: a
    network failure or a 5xx after init's budget. Never a refusal (401/403/
    404/409/422: going offline would only defer the same refusal) and never
    an attach (PROBE_RUN_ID names a run only the server has)."""
    from ...settings.settings import env_run_id
    from ...delivery.offline.offline import fallback_enabled

    if not fallback_enabled() or env_run_id():
        return False
    if isinstance(exc, errors.WaitsInOutbox):
        return False  # its home's create is pending here: an offline run would make that slug a second time (R5-6)
    return isinstance(exc, (errors.TransportError, errors.ServerError))


def _should_defer_create(exc: BaseException, client: Any) -> bool:
    """Whether init opens the run DEFERRED (outbox T9.8): Probe did not answer the create within init's budget,
    by D1's rule (unreachable, a 5xx, 408 or 429; a create is replay-safe by its 0268 key). Never a refusal, never
    a join (PROBE_RUN_ID names a run only the server has), never here under `PROBE_INIT_FALLBACK=offline`: a run
    whose home's create is pending here defers there too, behind that create (`open_past_held_home`), so an offline
    sync never makes the slug a second time."""
    from ...settings.settings import env_run_id
    from ...delivery.offline.offline import fallback_enabled
    from ...delivery.offline.deferred import is_deferrable

    if fallback_enabled() or env_run_id() or os.environ.get("PROBE_RUN_ID", "").strip():
        return False
    if isinstance(exc, errors.InvalidEndpointError):
        # Waiting fixes a page in front of Probe's own API, never a wrong address (C3); a run that must record
        # raises either way.
        from ...settings.hosted import is_hosted_api

        if is_recording_required.get() or not is_hosted_api(exc.base_url):
            return False
    return is_deferrable(exc, client)


def _defer_create(kw: dict, client: "Client", *, reinit_mode: str, capture: dict,
                  failure: BaseException) -> "Run | None":
    """Open the run init could not create, in the outbox, for its drain to create once Probe answers. None (init
    raises its own failure) when the create LANDED (a second run would be wrong) or the run cannot wait for Probe
    (an `on_conflict` only the server settles, an argument a queued create cannot carry)."""
    from ....foundation.safe_warn import safe_warn

    sent_create = getattr(client, "_last_run_create", None)
    try:
        return _init_offline(
            kw, sent=sent_create, reinit_mode=reinit_mode, capture=capture, deferred_client=client,
            cause=failure,
        )
    except errors.ValidationError as why:
        safe_warn.warn(f"probe: {errors.describe_unreachable(failure)}, and this run cannot wait for it ({why}); raising the failure")
        return None


def _fall_back_offline(
    kw: dict,
    sent_create: dict | None,
    settings: Any = None,
    *,
    reinit_mode: str = "default",
    capture: dict | None = None,
    why: str | None = None,
) -> "Run | None":
    """Record offline what init could not open: `PROBE_INIT_FALLBACK=offline` after the API failed, or (``why``,
    the ladder's rung 3) a refusal below the bar, which the queue's notice names beside `probe sync`.

    ``sent_create`` is the last run create this init sent, if it got that far
    (`Client._create_idempotently`). One that did not land is recorded as an
    offline create UNDER ITS KEY, with the request kept beside it: `probe sync`
    sends the offline create first and replays the kept request only if the
    server says that key already made a run (its answer was lost), so a create
    that landed is found, not duplicated, and one that did not becomes a real
    offline run (offline, the real start time) -- whatever the failure looked
    like from here (a lost answer, a gateway 503, a refused connection).

    None -- and init raises its own failure -- when recording offline would be
    wrong: the create LANDED (init failed after it; a second, offline run would
    duplicate it), or offline cannot do what init was asked (an argument or a
    `PROBE_RUN_ID` an offline run cannot take; see `offline.open_offline_run`).
    An ``external_id`` with the default ``on_conflict`` opens as a linked retry (D33)."""
    from ....foundation.safe_warn import safe_warn

    cause = "the API could not be reached (PROBE_INIT_FALLBACK=offline)" if why is None else why
    if sent_create is not None and sent_create.get("landed"):
        safe_warn.warn(
            f"probe: {cause}, and this run was not recorded offline: its "
            "create reached the server before init failed, so an offline copy would be "
            "a second run; raising the failure that ended init"
        )
        return None
    try:
        # The online client's settings: the server this run was meant for, which
        # the queue records and `probe sync` checks it is delivered to.
        return _init_offline(
            kw,
            sent=sent_create,
            # A reason in place of True: the queue's notice says why it records offline.
            fallback=cause,
            settings=settings,
            reinit_mode=reinit_mode,
            capture=capture,
        )
    except errors.ValidationError as refused:
        safe_warn.warn(
            f"probe: {cause}, and this run could not be recorded offline ({refused}); "
            "raising the failure that ended init"
        )
        return None
from probe.sdk.fluent.attach import _join_from_env, _nonzero_global_rank  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.bindings import _Binding, _bind_new  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.exit import _install_exit_hooks, _install_sigterm_flush  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.ray import _arm_ray_trial_exit  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.run_openers.offline import _init_offline  # noqa: E402 -- pieces need each other; the front door loads this one first
