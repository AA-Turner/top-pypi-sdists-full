"""Bind a run recorded with no network (PROBE_MODE=offline, or the fallback)."""

from __future__ import annotations
import os
from typing import TYPE_CHECKING, Any

from ... import errors

if TYPE_CHECKING:

    from ...run.run import Run


def _init_offline(
    kw: dict,
    *,
    sent: dict | None = None,
    fallback: bool = False,
    settings: Any = None,
    reinit_mode: str = "default",
    capture: dict | None = None,
    deferred_client: Any = None,
    waits_for: str | None = None,
    cause: BaseException | None = None,
) -> "Run":
    """``PROBE_MODE=offline`` (or the init fallback): bind a run recorded with
    no network (unbound under ``reinit="create_new"``, as online). See
    :mod:`probe.sdk.delivery.offline`. The exit hooks close it (a queued close, no
    waiting). What the run reads and writes is recorded as online (F6) and
    queued with its other writes at the close, for ``probe sync`` to deliver;
    ``capture_reads`` / ``capture_outputs`` / ``ignore`` (popped from ``kw``, or
    handed over by the fallback in ``capture``) shape it. The crash breadcrumb
    is skipped: it needs the server.

    ``deferred_client``: the online client whose create Probe did not answer (outbox T9.8). The run is then
    DEFERRED, not offline: it queues in that client's outbox, which delivers it once Probe answers. ``waits_for``:
    why it waits when Probe answered (its home's create is queued there, #6849 R3-2); ``cause``: what failed otherwise."""
    from ...settings.settings import env_run_id
    from ...delivery.offline.offline import LOCAL_PREFIX

    kw.pop("keep_secrets", None)  # on already (`init`)
    capture = dict(capture or {})
    for name in ("capture_reads", "capture_outputs", "ignore"):
        if name in kw:
            capture[name] = kw.pop(name)
    named = os.environ.get("PROBE_RUN_ID", "").strip()
    if named.startswith(LOCAL_PREFIX) and not fallback and deferred_client is None:
        return _attach_offline(named, kw, reinit_mode=reinit_mode, capture=capture)
    if named:
        raise errors.ValidationError(
            "PROBE_MODE=offline cannot attach to PROBE_RUN_ID: that run exists only on "
            "the server. Unset PROBE_RUN_ID to record a new run offline."
        )
    if env_run_id():
        raise errors.ValidationError(
            "PROBE_MODE=offline cannot record with a per-run PROBE_TOKEN: it records only "
            "the run `probe exec` opened, which exists only on the server."
        )
    from ...delivery.offline.offline import open_offline_run
    from ...client import to_key_metrics

    ignore = _normalized_ignore(capture.get("ignore"))
    key_metrics = kw.pop("key_metrics", None)
    pinned = to_key_metrics(key_metrics) if key_metrics is not None else None
    if deferred_client is not None:
        from ...delivery.offline.deferred import open_deferred_run

        run = open_deferred_run(kw, client=deferred_client, sent=sent, waits_for=waits_for, cause=cause)
    else:
        run = open_offline_run(kw, sent=sent, fallback=fallback, settings=settings)
    if pinned is not None:
        # Journaled after the offline create, so `probe sync` sends it once the run exists (K11).
        run._send_key_metrics(pinned, run_type=run.data.get("run_type"))
    _bind_new(_Binding(run=run, close_client=run._client), reinit_mode)
    _install_exit_hooks()
    _install_sigterm_flush()
    _start_offline_lineage(run, capture, ignore)
    _start_offline_log(run, capture)
    if deferred_client is not None:
        # Its snapshot at open, as online (review of #6875, I1): record, bytes and row queue behind its create.
        deferred_client._maybe_auto_snapshot(run, kw.get("snapshot"), ignore)
    return run


def _attach_offline(named: str, kw: dict, *, reinit_mode: str, capture: dict) -> "Run":
    """Join the offline run an offline `execute()` handed this process (``PROBE_RUN_ID=local:<key>``),
    as an online child joins its launcher's run: `project=FROM_ENV` accepted, other identity
    arguments refused (no server to check them against), the rest named. A deferred run (T9.8) is checked against
    what its launcher typed, as online (D30): a matching home is accepted and the script's name is queued.
    Its description and intent are queued for a run whose launcher typed none (`script_text`)."""
    from ...client import FROM_ENV
    from ...delivery.offline.deferred import read_deferred_manifest
    from ...delivery.offline.offline import attach_offline_run
    from ..attach import _CHOOSING_KWARGS, _IDENTITY_KWARGS, _LABEL_KWARGS, _nonzero_global_rank, _should_join_launchers_run, apply_declared, read_declared
    from ...values.values import to_config
    from ..script_text import TEXT_KWARGS, queue_script_text, read_script_text

    # Before any warning, as online: init drops a bad one and joins again.
    run_type, total_steps = read_declared(kw)
    config = to_config(kw["config"]) if kw.get("config") is not None else None
    kw = {k: v for k, v in kw.items() if k not in ("run_type", "total_steps", "config")}
    name, authored_by, text = kw.get("name"), kw.get("authored_by"), read_script_text(kw)
    if kw.get("project") is FROM_ENV:
        kw = {k: v for k, v in kw.items() if k != "project"}
    launcher = read_deferred_manifest(named)
    rename = None
    if launcher is not None:
        kw, rename = _check_against_launcher(named, kw, launcher, _CHOOSING_KWARGS)
    kw = {k: v for k, v in kw.items() if k not in TEXT_KWARGS and not (k == "authored_by" and text)}
    # A script's `slug=` only labels the run: ignored with the warning below, never refused (D34).
    conflicting = sorted(k for k in _IDENTITY_KWARGS if kw.get(k) is not None and k not in _LABEL_KWARGS)
    if conflicting and _should_join_launchers_run(conflicting, named, stacklevel=5):
        kw = {k: v for k, v in kw.items() if k not in conflicting}  # the launcher chose (Revision 5)
        conflicting = []
    if conflicting:
        raise errors.ValidationError(
            f"probe.init() received {', '.join(conflicting)} while PROBE_RUN_ID={named} is set. "
            "The run is already chosen by the environment -- an offline launcher opened it "
            "and handed it to this process. Drop those arguments to join that run, or unset "
            "PROBE_RUN_ID to create a new one."
        )
    dropped = sorted(k for k, v in kw.items() if v is not None)
    if dropped:
        from ....foundation.safe_warn import safe_warn  # may name a `slug=`, which never stops a run (D34)

        safe_warn.warn(
            f"probe.init() ignored {', '.join(dropped)} while attaching to PROBE_RUN_ID={named}: "
            "an attach joins a run that already exists, so creation-time arguments have "
            "nothing to apply to.",
            stacklevel=4,
        )
    ignore = _normalized_ignore(capture.get("ignore"))
    run = attach_offline_run(named)
    run._set_ignore(ignore)  # before the hand-off below reads it
    # The launcher on this host collects our reads and sweeps our folder with ITS rules.
    run._hand_ignore_to_launcher()
    if _nonzero_global_rank() is not None:
        run._sends_terminal_status = False  # rank 0 and the launcher own the verdict, as online
    _bind_new(_Binding(run=run, close_client=run._client, attached=True), reinit_mode)
    _install_exit_hooks()
    _install_sigterm_flush()
    if rename is not None and _nonzero_global_rank() is None:
        _queue_script_name(run, named, launcher, *rename)
    if text and _nonzero_global_rank() is None:
        queue_script_text(run, named, text, name=name, authored_by=authored_by)
    if config is not None and _nonzero_global_rank() is None:
        run.update_config(config)
    if _nonzero_global_rank() is None:
        apply_declared(run, run_type=run_type, total_steps=total_steps)
    _start_offline_lineage(run, capture, ignore)
    _start_offline_log(run, capture)
    return run


def _check_against_launcher(named: str, kw: dict, launcher: dict, choosing: tuple) -> tuple[dict, tuple | None]:
    """``kw`` without what agrees with the deferred run's launcher (D30, as online): a `project`/`experiment`/`slug`
    equal to the one it typed, and the script's name (returned as ``(name, authored_by)`` to queue when the
    launcher's name is not kept). A kept name that differs, a different `slug`, a `question` or `hypothesis`, is named
    as ignored. Raises for a home that differs: the run is already chosen."""
    from ..attach import _LABEL_KWARGS

    verdicts = {k: _check_launcher_ref(kw[k], launcher.get(k)) for k in choosing if kw.get(k) is not None}
    relabels = sorted(k for k, agrees in verdicts.items() if agrees is False and k in _LABEL_KWARGS)
    conflicting = sorted(k for k, agrees in verdicts.items() if agrees is False and k not in _LABEL_KWARGS)
    unchecked = sorted(k for k, agrees in verdicts.items() if agrees is None)
    # Both warnings can name a `slug=`, which never stops a run (D34): never raised, even under `-W error`.
    from ....foundation.safe_warn import safe_warn
    from ..attach import _should_join_launchers_run

    if conflicting and _should_join_launchers_run(conflicting, named, stacklevel=6):
        kw = {k: v for k, v in kw.items() if k not in conflicting}  # the launcher chose (Revision 5)
        conflicting = []
    if unchecked and not conflicting:
        safe_warn.warn(
            f"probe.init() could not check {', '.join(unchecked)} against PROBE_RUN_ID={named}: its launcher named "
            "it another way or not at all, and Probe cannot be asked now. Joining that run.",
            stacklevel=5,
        )
    if conflicting:
        raise errors.ValidationError(
            f"probe.init() received {', '.join(conflicting)} while PROBE_RUN_ID={named} is set, and its launcher "
            f"opened that run under {', '.join(f'{k}={launcher.get(k)!r}' for k in conflicting)}. Drop those "
            "arguments to join that run, or unset PROBE_RUN_ID to create a new one."
        )
    kw = {k: v for k, v in kw.items() if k not in choosing}
    name, rename = kw.pop("name", None), None
    dropped = sorted(k for k in ("question", "hypothesis") if kw.pop(k, None) is not None)
    dropped += [f"{k} (its launcher opened it as {launcher.get(k)!r})" for k in relabels]
    if name is not None and name != launcher.get("name"):
        if launcher.get("is_name_kept"):
            dropped.append("name (the launcher's name is kept)")
        else:
            rename = (name, kw.pop("authored_by", None))
    if dropped:
        safe_warn.warn(
            f"probe.init() ignored {', '.join(dropped)} while attaching to PROBE_RUN_ID={named}: the run's launcher "
            "opened it, so creation-time arguments have nothing to apply to.",
            stacklevel=5,
        )
    return kw, rename


def _check_launcher_ref(script_ref: Any, launcher_ref: Any) -> bool | None:
    """Whether the script's ``project``/``experiment``/``slug`` names what its deferred run's launcher typed: True
    for the same ref, False for a different one in the same form (two slugs, two ids), None when it cannot be told
    without Probe (the launcher typed none, or the other form: an id against a slug), which joins with a warning
    as online does when it cannot check (D30)."""
    from ...client import _is_uuid

    def read_form(ref: Any) -> tuple[str, str]:
        text = str(ref).strip()
        if text.startswith("slug:"):
            return "slug", text[len("slug:"):]  # what follows is a slug, whatever it looks like (as online)
        bare = text[len("id:"):] if text.startswith("id:") else text
        return ("id", bare.lower()) if _is_uuid(bare) else ("slug", text)

    if launcher_ref is None or str(launcher_ref).strip() == "":
        return None
    (script_form, script), (launcher_form, launcher) = read_form(script_ref), read_form(launcher_ref)
    if script_form != launcher_form:
        return None
    return script == launcher


def _queue_script_name(run: "Run", named: str, launcher: dict, name: str, authored_by: str | None) -> None:
    """The script's name for its launcher's deferred run, queued right behind the create (A10, as online). Marked
    `script_name` (D10) with no epoch, which no run has yet: a rename the queue delivers after a later attempt took
    the run over is refused by its earlier writers, as online."""
    from ...client import make_script_name_patch
    from ...routes import WriteOp, path_for

    run._client.write("PATCH", path_for(WriteOp.RUN_PATCH, named), {
        **make_script_name_patch(name, launcher.get("name"), authored_by), "script_name": True,
    }, blocking=False)
    run._data = {**run._data, "name": name}


def _normalized_ignore(ignore: Any) -> Any:
    if ignore is None:
        return None
    from ...recording_rules import recording_rules as _ignore

    try:
        return _ignore.normalize(ignore)
    except ValueError as exc:
        raise errors.ValidationError(str(exc)) from None


def _start_offline_log(run: "Run", capture: dict) -> None:
    """What the run prints, kept as its log in its queue for `probe sync` (T18): the log only, output files
    stay online-only. A no-op when a launcher on this host (an offline `execute()`) tees this process."""
    try:
        run._start_capture(capture_outputs=capture.get("capture_outputs"), should_keep_files=False)
    except Exception:  # noqa: BLE001 -- the log is never a reason for a run not to open
        pass


def _start_offline_lineage(run: "Run", capture: dict, ignore: Any) -> None:
    """Record what the run reads and writes into its queue. Never a gate, as online. No
    recovery from here: an offline client has no server to send other runs' leftovers to."""
    try:
        from ...capture import lineage as _inputs

        run._set_ignore(ignore)
        if _inputs.start(
            run.id,
            capture_reads=capture.get("capture_reads"),
            capture_outputs=capture.get("capture_outputs"),
            client=run._client,
            ignore=run._ignore_rules(),
            offline_dir=run.offline_dir,
        ):
            _inputs.bind_workers(run.id)
    except Exception:  # noqa: BLE001
        pass
from probe.sdk.fluent.bindings import _Binding, _bind_new  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.fluent.exit import _install_exit_hooks, _install_sigterm_flush  # noqa: E402 -- pieces need each other; the front door loads this one first
