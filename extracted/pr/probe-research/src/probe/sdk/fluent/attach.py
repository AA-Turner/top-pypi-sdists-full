"""attach to the run a launcher exported (PROBE_RUN_ID, per-run token), and read this process's global rank."""

from __future__ import annotations
import hashlib
import multiprocessing
import os
import uuid
import warnings
from typing import TYPE_CHECKING, Any

from .. import errors
from ...foundation.process_rank import read_process_ranks
from ..client.client import Client
from ..client import FROM_ENV, to_key_metrics
from ..values.run_type import LibraryRunType, to_run_type
from ..values.total_steps import to_total_steps
from ..values.values import to_config
from .script_text import TEXT_KWARGS, offer_script_text, read_script_text

if TYPE_CHECKING:
    from collections.abc import Callable

    from ..run.run import Run


#: Kwargs that CHOOSE where a run is. When PROBE_RUN_ID already chose one, they must
#: name that run's own home (D30, Codex O9: an agent-written script carries its slugs
#: and may be launched under `probe exec`); a different one is a contradiction, not a
#: refinement: silently preferring either side is how telemetry lands on a run nobody
#: was looking at. `project=probe.FROM_ENV` always agrees: the launcher chose.
_CHOOSING_KWARGS = ("experiment", "project", "slug")
#: Of those, the ones that only LABEL the run: a different one is ignored with the "ignored" warning,
#: never refused, because a slug never stops a run (D24, D34). A matching one is accepted silently.
_LABEL_KWARGS = ("slug",)
#: Kwargs that DESCRIBE a run or experiment at creation: an attach has nothing to apply
#: them to, so they are named in the "ignored" warning (a matching name is not).
_DESCRIBING_KWARGS = ("name", "question", "hypothesis")
#: Every kwarg that names or describes a run (the integrations drop them under a launcher).
_IDENTITY_KWARGS = _CHOOSING_KWARGS + _DESCRIBING_KWARGS
#: Kwargs an attach applies to the joined run (rank 0), so never named as ignored.
_APPLIED_KWARGS = ("config", "run_type", "total_steps", "key_metrics", "hw", "snapshot", *TEXT_KWARGS)
#: The run's flags (0586): set only by whoever CREATES the run, never on an attach. The attach path also reopens a
#: dead run, so applying them here would undo a person's later `probe run set`. They get their own warning.
_CREATOR_FLAG_KWARGS = ("hidden", "email_alerts")


#: The PROBE_RUN_ID this process exported from a per-run token, so a later
#: init() under another token never reads it as the user's choice.
_EXPORTED_RUN_ID: str | None = None

#: This process could not join the run PROBE_RUN_ID named and opened its own (`fluent._start_new_run_instead`, which
#: unsets the variable): a later init still has leftover attach arguments, and stopping then would lose the training done.
_has_unjoined_run = False


def mark_unjoined_run() -> None:
    """Remember it here and, for the workers `multiprocessing` starts without this memory, in the environment."""
    global _has_unjoined_run
    from ..run.launch.execute import UNJOINED_RUN_ENV

    _has_unjoined_run = True
    os.environ[UNJOINED_RUN_ENV] = f"{os.getpid()}:{_get_job_digest()}"


def has_unjoined_run() -> bool:
    """Whether this process, or the job it is a worker of, could not join its launcher's run."""
    from ..run.launch.execute import UNJOINED_RUN_ENV

    return _has_unjoined_run or _is_worker_of(os.environ.get(UNJOINED_RUN_ENV, ""))


def is_run_named_by_token() -> bool:
    """Whether a run token alone names this process's run: no PROBE_RUN_ID, or the one `init()` exported after it
    joined by that token (D15)."""
    named = os.environ.get("PROBE_RUN_ID", "").strip()
    return not named or named == _EXPORTED_RUN_ID


def _get_job_digest() -> str:
    """Names this job: `multiprocessing` makes one random key per job and hands it to every worker, theirs included,
    before the worker imports the script. Never the key itself."""
    return hashlib.sha256(multiprocessing.current_process().authkey).hexdigest()[:16]


def _is_worker_of(mark: str) -> bool:
    """Whether the job that left ``mark`` is this process's own. Any other process that inherits the environment (a job
    it submits, one it becomes by `exec`) has another key; a pid alone repeats between those and between containers."""
    pid, _, digest = mark.partition(":")
    if digest == _get_job_digest():
        return True
    # A forkserver imports the script before it has the job's key. It keeps the first process's name; a worker does not.
    process = multiprocessing.current_process()
    is_forkserver = getattr(process, "_inheriting", False) and process.name == "MainProcess"
    return is_forkserver and str(os.getppid()) == pid


def _adopt_run_token(run_id: str, client: Client | None) -> str:
    """The run to attach to, given a per-run token (`probe_run_`).

    A per-run token records one run, so it names that run itself: a job given
    only PROBE_TOKEN attaches to it (and `_attach_from_env` exports the id once
    attached, for the CLI inside the job). A PROBE_RUN_ID naming another run is
    refused here rather than at the first write. Any other credential -- the
    client's own, which wins over the environment's -- leaves `run_id` as it was."""
    if run_id and run_id == _EXPORTED_RUN_ID:
        run_id = ""
    token_run = _get_sent_token_run_id(client)
    if token_run is None:
        return run_id
    if not run_id:
        return token_run
    try:
        same = uuid.UUID(run_id) == uuid.UUID(token_run)
    except ValueError:
        return run_id  # a slug: the server resolves it and refuses another run
    if not same:
        raise errors.ValidationError(
            f"PROBE_RUN_ID={run_id} but PROBE_TOKEN is a per-run token for run {token_run}, "
            "which records that run only. Unset PROBE_RUN_ID, or give this job the token "
            "`probe exec` printed for its own run."
        )
    return run_id


def _has_run_to_join(client: Client | None) -> bool:
    """Whether `_join_from_env` has a run to join, asked before any request (``client`` None: the one init builds)."""
    try:
        return bool(_adopt_run_token(os.environ.get("PROBE_RUN_ID", "").strip(), client))
    except errors.ValidationError:
        return True  # PROBE_RUN_ID and the token name two runs: the join says so


def _should_join_launchers_run(conflicting: list[str], run_id: str, *, stacklevel: int = 4) -> bool:
    """``probe.init()`` named another home than the run its launcher chose (online or offline): the launcher chose, so
    the job joins that run, with one warning naming what it ignored (Revision 5). False under `PROBE_STRICT=1` and in
    the CLI, which raise as before."""
    from ..guard import is_strict

    if is_strict():
        return False
    from ...foundation.safe_warn import safe_warn  # never raises, even under `-W error`

    safe_warn.warn(
        f"probe.init() ignored {', '.join(conflicting)} while PROBE_RUN_ID={run_id} is set: the launcher chose this "
        "run, so this job joins it. Drop those arguments, or unset PROBE_RUN_ID to open a run of its own.",
        stacklevel=stacklevel,
    )
    return True


def _attach_from_env(client: Client, kw: dict) -> "Run | None":
    """Attach to the run named by PROBE_RUN_ID (`_join_from_env`) and apply the script's choices to it, or None."""
    joined = _join_from_env(client, kw)
    if joined is None:
        return None
    run, apply_choices = joined
    apply_choices()
    return run


def _join_from_env(client: Client, kw: dict) -> "tuple[Run, Callable[[], None]] | None":
    """Join the run named by PROBE_RUN_ID, or None if there is none: the run, and what applies the script's choices
    to it (its name, config, type, total steps, key metrics), run apart so a failure there never reads as the join's.

    The epoch rides along when the launcher exported one: a run id names a ROW,
    not an execution attempt, and without the epoch a stale process holding an
    old id would attach to a row a newer attempt had already reopened and
    inherit its write authority.

    ``project=`` / ``experiment=`` / ``slug=`` naming the run's own home (or the run)
    are accepted, and so is ``project=probe.FROM_ENV`` (D30); a DIFFERENT home is ignored with a
    warning, since the launcher chose (Revision 5; `PROBE_STRICT=1` raises), and a different ``slug=``
    is ignored with a warning (D34). The environment has already chosen the
    run; a caller naming another either does not know that or is running the wrong
    script, and both deserve to find out at import rather than at read time.
    """
    global _EXPORTED_RUN_ID
    named = os.environ.get("PROBE_RUN_ID", "").strip()
    run_id = _adopt_run_token(named, client)
    if not run_id:
        return None
    _refuse_join_without_token(client, run_id)
    # Before any request or warning: init drops a bad one and joins again.
    run_type, total_steps = read_declared(kw)
    config = to_config(kw["config"]) if kw.get("config") is not None else None
    pinned = to_key_metrics(kw["key_metrics"]) if kw.get("key_metrics") is not None else None
    from_token = run_id != named or (bool(named) and named == _EXPORTED_RUN_ID)
    if kw.get("stage") is not None:
        # The run's stage is the launcher's to set (R34): named on its own, not in the generic list below.
        kw = {k: v for k, v in kw.items() if k != "stage"}
        from ...foundation.safe_warn import safe_warn  # never raises, even under `-W error`

        safe_warn.warn(
            f"probe.init() ignored stage= while attaching to PROBE_RUN_ID={run_id}: "
            "the launcher sets the stage: probe exec --stage",
            stacklevel=3,
        )
    if kw.get("project") is FROM_ENV:
        kw = {k: v for k, v in kw.items() if k != "project"}
    choosing = {k: kw[k] for k in _CHOOSING_KWARGS if kw.get(k) is not None}
    data, unchecked, verdicts = None, [], {}
    if choosing:
        data = client.get_run(run_id)
        verdicts = {k: _is_this_runs_home(client, data, k, str(ref)) for k, ref in choosing.items()}
        unchecked = sorted(k for k, agrees in verdicts.items() if agrees is None)
        conflicting = sorted(k for k, agrees in verdicts.items() if agrees is False and k not in _LABEL_KWARGS)
    else:
        conflicting = []
    if conflicting and _should_join_launchers_run(conflicting, run_id):
        kw = {k: v for k, v in kw.items() if k not in conflicting}  # the launcher chose (Revision 5)
        conflicting = []
    if conflicting and from_token:
        raise errors.ValidationError(
            f"probe.init() received {', '.join(conflicting)}, but PROBE_TOKEN is a per-run "
            f"token for run {run_id}: it records that run only, which a launcher opened for "
            "this job. Drop those arguments to join it."
        )
    if conflicting:
        raise errors.ValidationError(
            f"probe.init() received {', '.join(conflicting)} while PROBE_RUN_ID="
            f"{run_id} is set. The run is already chosen by the environment -- a "
            "launcher opened it and handed it to this process. Drop those "
            "arguments to join that run, or unset PROBE_RUN_ID to create a new "
            "one; doing both would write this job's telemetry onto whichever run "
            "happened to win."
        )
    # Everything else a caller passed is DROPPED -- attach_run has no use for
    # it. Silence there is its own failure: tags would simply not
    # arrive. Name them. `config` (plan (c)), `run_type`, `total_steps`, `description` and `intent`
    # are the exceptions: they reach the joined run below, from global rank 0 only;
    # `hw` starts (or keeps off) this machine's hardware collector, as a create's does; `snapshot` this job's own
    # record of its packages and machine.
    agreed = {k for k, agrees in verdicts.items() if agrees}  # a different slug is named as ignored below
    name, text = kw.get("name"), read_script_text(kw)
    if name is not None and data is None:
        data = _read_run_quietly(client, run_id)  # whether the launcher's name is kept decides the next line
    # A name equal to the run's is not news. One the launcher left unkept (a slug or a placeholder) is
    # applied below, from global rank 0; a kept one is reported as ignored.
    same_name = data is not None and name == data.get("name")
    names_run = name is not None and not same_name and data is not None and not data.get("name_customized")
    dropped = sorted(
        k for k, v in kw.items()
        if v is not None and k not in _APPLIED_KWARGS and k not in _CREATOR_FLAG_KWARGS and k not in agreed and not (k == "name" and (same_name or names_run))
        and not (k == "authored_by" and (names_run or text))
    )
    flags = [k for k in _CREATOR_FLAG_KWARGS if kw.get(k) is not None]
    if flags:
        warnings.warn(
            f"probe.init() did not apply {', '.join(flags)} while attaching to PROBE_RUN_ID={run_id}: "
            "the run's flags come from whoever creates it. Set them on the launcher (`probe exec --hidden "
            "--no-email-alerts`).",
            stacklevel=3,
        )
    # These two can carry a script's `slug=`, which never stops a run (D34): never raised, even under `-W error`.
    from ...foundation.safe_warn import safe_warn

    if unchecked:
        safe_warn.warn(
            f"probe.init() could not check {', '.join(unchecked)} against PROBE_RUN_ID={run_id} "
            "(a per-run PROBE_TOKEN reads only its run): joining that run.",
            stacklevel=3,
        )
        dropped = [k for k in dropped if k not in unchecked]
    if dropped:
        safe_warn.warn(
            f"probe.init() ignored {', '.join(dropped)} while attaching to "
            f"PROBE_RUN_ID={run_id}: an attach joins a run that already exists, "
            "so creation-time arguments have nothing to apply to. Set them on "
            "the launcher that opened the run, or with run.set_* afterwards.",
            stacklevel=3,
        )
    raw_epoch = os.environ.get("PROBE_RUN_EPOCH", "").strip()
    try:
        write_epoch = int(raw_epoch) if raw_epoch else None
    except ValueError:
        # An unreadable epoch is not a reason to refuse the attach: the server
        # still fences on its own copy. Warn and attach unfenced.
        warnings.warn(
            f"PROBE_RUN_EPOCH={raw_epoch!r} is not an integer; attaching without "
            "the writer-epoch fence",
            stacklevel=3,
        )
        write_epoch = None
    run = client.attach_run(
        data if data is not None else run_id,
        heartbeat=True,
        # Beats from here say "the job itself is reporting", which is what
        # stamps attached_at. The launcher's own beats deliberately do not.
        attached=True,
        # A queued job can reach its run after the created-sweep already ended
        # it. Reopening is how a late start rejoins instead of beating into a
        # silent no-op for the rest of its life.
        reopen_if_dead=True,
        write_epoch=write_epoch,
        # D15: a token with no launcher's PROBE_RUN_ID beside it never reopens a run that already ran.
        is_token_alone=from_token,
    )
    _start_hardware(client, run, kw.get("hw"))
    from ..run.files.job_record import start_job_record

    start_job_record(run, kw.get("snapshot"), is_first_rank=_nonzero_global_rank() is None)
    # One line, because the alternative is a researcher wondering why their
    # curves are on a run they did not create. A reopen names how the run had ended (report 7).
    via = "its per-run PROBE_TOKEN" if from_token else "PROBE_RUN_ID"
    reopened_from = getattr(run, "_reopened_from", None)
    if reopened_from:
        print(f"probe: reopened run {run.slug or run.id} ({reopened_from}) as a new attempt via {via}", flush=True)
    else:
        print(f"probe: attached to run {run.slug or run.id} via {via}", flush=True)
    if from_token:
        # For the CLI inside the job (`probe artifact add` anchors to the run).
        _EXPORTED_RUN_ID = os.environ["PROBE_RUN_ID"] = str(run.id)
    read_name, authored_by = (data or {}).get("name"), kw.get("authored_by")

    def apply_choices() -> None:
        _apply_script_choices(client, run, name=name if names_run else None, read_name=read_name,
                              authored_by=authored_by, text=text, text_name=name, config=config, run_type=run_type,
                              total_steps=total_steps, pinned=pinned)

    return run, apply_choices


def _start_hardware(client: Client, run: "Run", should_collect: bool | None) -> None:
    """The joined job samples its own machine (D6): one collector per host by the machine's lock, so many ranks
    joining, or a launcher already collecting here, start no second one. ``hw=False``/``PROBE_HW=0`` keep it off."""
    from ..delivery.transport.deadlines import without_patience
    from ..hardware import wiring as hw_wiring

    with without_patience():  # best-effort capture, never part of the join's budget
        run._hw_monitor = hw_wiring.maybe_start(client, run, should_collect)
        hw_wiring.watch_checkpoint_disk(client, run, should_collect)


def _apply_script_choices(client: Client, run: "Run", *, name: str | None, read_name: str | None,
                          authored_by: str | None, text: dict[str, str], text_name: str | None, config: Any,
                          run_type: str | None, total_steps: int | None, pinned: Any) -> None:
    """From global rank 0, once per job: what the script chose that the launcher's run lacks."""
    if name is not None and _nonzero_global_rank() is None:
        named = _apply_script_name(client, str(run.id), name, read_name, authored_by,
                                   write_epoch=getattr(run, "write_epoch", None))
        if named is not None:
            run._data = {**run._data, **named}  # the handle reads the name the run now has
    if text and _nonzero_global_rank() is None:
        offer_script_text(client, run, text, name=text_name, authored_by=authored_by)
    if config is not None and _nonzero_global_rank() is None:
        # Under `probe exec` the launcher created the run without the script's
        # config, so this is the only place it can arrive. One rank is enough:
        # every rank of a job passes the same config.
        run.update_config(config)
    if _nonzero_global_rank() is None:  # one rank is enough: every rank of a job passes the same
        apply_declared(run, run_type=run_type, total_steps=total_steps)
    if pinned is not None and _nonzero_global_rank() is None:
        run._send_key_metrics(pinned, run_type=run_type)  # after the type PATCH, so it pins the declared type's list


def read_declared(kw: dict) -> tuple[str | None, int | None]:
    """The type and total steps in ``kw``, checked."""
    run_type, total_steps = kw.get("run_type"), kw.get("total_steps")
    return (to_run_type(run_type) if run_type is not None else None,
            to_total_steps(total_steps) if total_steps is not None else None)


def apply_declared(run: "Run", *, run_type: str | None, total_steps: int | None) -> None:
    """The type and total steps a start gave for a run that was there before it (joined or continued): a choice, except
    the type a library opens its runs with, which fills only an undeclared one. The type is sent even when the run
    already reads it: an undeclared run reads `general`, and only a stored choice keeps a later sample batch from
    declaring it `rl`."""
    if run_type is not None:
        run.set_run_type(run_type, is_automatic=isinstance(run_type, LibraryRunType))
    if total_steps is not None:
        run.set_total_steps(total_steps)


def _read_run_quietly(client: Client, run_id: str) -> dict | None:
    """The joined run's row, or None when it cannot be read (then nothing is applied to it)."""
    try:
        return client.get_run(run_id)
    except Exception:  # noqa: BLE001 -- naming never costs the job its attach
        return None


def _apply_script_name(client: Client, run_id: str, name: str, read_name: str | None,
                       authored_by: str | None, *, write_epoch: int | None = None) -> dict | None:
    """Name the launcher's run after the script's ``probe.init(name=...)``, once: a compare-and-set on the
    name read, so a rename meanwhile (409) stands. Declared as the script declared it, else undeclared and kept
    like a create-time name. The run's row as renamed, or None when it was not, or the rename waits in the outbox
    for Probe (T9.8, A10: an unreachable Probe used to drop it). `script_name` + this attempt's `write_epoch`
    (D10): the server names the run on its first attempt only, and fences a rename an older attempt queued."""
    from ...foundation.safe_warn import safe_warn  # never raises, even under `-W error`
    from ..answer_records.patch_outcomes import PatchFate, PatchOutcome, warn_outcome
    from ..client import make_script_name_patch
    from ..routes import WriteOp, path_for

    try:
        body = {**make_script_name_patch(name, read_name or name, authored_by), "script_name": True}
        if write_epoch is not None:
            body["write_epoch"] = int(write_epoch)
        row = client.write("PATCH", path_for(WriteOp.RUN_PATCH, run_id), body, sync=True, raise_permanent=True,
                           blocking=False)
        return row if isinstance(row, dict) and row.get("name") else None
    except errors.ConflictError:
        # Renamed, or its name kept, since it was read: theirs stands, and code finding the run by `name` must know.
        warn_outcome(client, PatchOutcome(run_id, PatchFate.KEPT, ("name",), script_name=name))
    except Exception as exc:  # noqa: BLE001 -- naming never costs the job
        safe_warn.warn(f"probe: could not name run {run_id} {name!r} ({type(exc).__name__}); it keeps its name",
                       stacklevel=4)
    return None


def _is_this_runs_home(client: Client, run: dict, kind: str, ref: str) -> bool | None:
    """Whether `ref`, passed as `kind=` beside PROBE_RUN_ID, names the joined run (`slug`) or
    its project or experiment (D30). None when this credential cannot look a slug up (a
    per-run token reads only its run)."""
    from ..client.ids import _id_ref

    if kind == "slug":
        return ref in (run.get("slug"), str(run.get("id")))
    experiment_id = str(run.get("experiment_id") or "").lower()
    project_id = str(run.get("project_id") or "").lower()
    reads_only_its_run = _is_run_token(client)
    if _id_ref(ref):
        wanted = ref.removeprefix("id:").lower()
    elif reads_only_its_run:
        return None
    else:
        slug = ref.removeprefix("slug:")
        try:
            row = client.resolve_project(slug) if kind == "project" else client.resolve_experiment(slug)
        except (errors.WaitsInOutbox, errors.HeldInDaemonOutbox, errors.CreateRefused):
            return None  # its create is held here (or in the daemon's queue): by the slug Probe would answer with another row (#6849 R4-3)
        if row is None:
            return False
        wanted = str(row["id"]).lower()
    if kind == "experiment":
        return bool(experiment_id) and wanted == experiment_id
    if project_id and project_id != experiment_id:
        return wanted == project_id
    if not experiment_id:
        return False
    if reads_only_its_run:
        return None
    # The leaf shape names the experiment as the run's project: ask the experiment for its own.
    return str(client.get_experiment(experiment_id).get("project_id")).lower() == wanted


def _is_run_token(client: Client) -> bool:
    """This client's credential is a per-run token (`probe exec`'s hand-off)."""
    return _get_sent_token_run_id(client) is not None


def _refuse_join_without_token(client: Client, run_id: str) -> None:
    """D21: a job given PROBE_RUN_ID and no credential (a plain `probe exec`, a `kubectl exec` that forwards no
    environment) is told how its launcher hands it the run's token, before any request. A client without real
    settings (a test double) or a credential clash (the transport names it) passes. The transport's settings are the
    ones its requests carry (a Client built on its own Transport may hold none of its own)."""
    settings = getattr(getattr(client, "transport", None), "settings", None) or getattr(client, "settings", None)
    if not callable(getattr(settings, "get_api_bearer", None)) or settings.get_api_bearer():
        return
    if getattr(settings, "credential_conflict", None) or getattr(settings, "foreign_key", None):
        return
    raise errors.AuthError(
        f"this job has PROBE_RUN_ID={run_id} but no token: launch it with `probe exec --name \"<title>\" --job-token -- <launcher>` "
        "and forward PROBE_TOKEN (with PROBE_RUN_ID and PROBE_RUN_EPOCH) into the job's environment (kubectl exec, "
        "ssh and Modal pass on none of the launcher's environment). For a job already running, "
        f"`probe run token {run_id}` prints the run's token."
    )


def _get_sent_token_run_id(client: Client | None) -> str | None:
    """The run the credential this client SENDS records, when it is a per-run token
    (`Settings.get_bearer_run_id`): a team key that outranks a run token on `token` restricts
    nothing, as in the transport and the journal. A client without real settings reads
    PROBE_TOKEN; None is the client `probe.init()` would build."""
    from ..settings.settings import resolve, run_token_run_id

    settings = resolve() if client is None else getattr(client, "settings", None)
    if callable(getattr(settings, "get_bearer_run_id", None)):
        return settings.get_bearer_run_id()
    return run_token_run_id(getattr(settings, "token", None) or os.environ.get("PROBE_TOKEN"))


def _nonzero_global_rank() -> int | None:
    """The global rank of this process when it is above 0, else None.

    ANY advertised rank above 0 counts: a worker is rank 0 only if every
    scheme that numbers it agrees. A rank whose own world size says the job is
    one process (``RANK=3 WORLD_SIZE=1``, a left-over export) does not count,
    and neither does a negative one (``RANK=-1``, "not distributed")."""
    for found in read_process_ranks(os.environ):
        if found.rank <= 0:
            continue
        if found.size is not None and found.size <= 1:
            continue
        return found.rank
    return None
