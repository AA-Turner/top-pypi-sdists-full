"""RunsResource (client.runs, typed reads) and RunsMixin, Client's methods: run(), the open door --
create, resume or attach, wrap the Run handle, auto snapshot (twin: app/runs)."""

from __future__ import annotations

import builtins
from contextvars import ContextVar
import os
import sys
import threading
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from typing import Any

from pydantic import BaseModel
from ....values import values as _coerce
from ....values.values import to_metadata
from ....values.times import to_iso_time
from ....values.run_type import to_run_type
from ....values.total_steps import to_total_steps
from .....foundation.safe_warn import safe_warn
from .....generated.sdk_models import (
    RunBundle,
    RunCountsOut,
    RunDetailOut,
    RunLineage,
    RunListLightOut,
    RunListLightRowOut,
    RunListRowOut,
    RunPageDetailOut,
    ProjectReadmeOut,
    RunReproduce,
    SandboxDiffResult,
    SandboxFileContent,
    TimelineEventOut,
    WriterOut,
)
from ....delivery.transport.transport import Page
from ...resource import Resource
from ..charts import to_key_metrics

from .... import errors
from ....keep_secrets import use_run_reason, warn_if_not_kept
from ....reads import ref_syntax as refs
from ....guard import JoinAdvice, drop_attach_arguments, refuse_attach_arguments
from ....delivery.transport.deadlines import pause_patience, without_patience


# Late import to avoid a cycle at module load (Run needs Client, Client returns Run).
from ....run.run import Run  # noqa: E402
from ....run.closing.pod_spill import save_spill_url  # noqa: E402
from probe.sdk.missing_text import NamedKind, say_missing_text
from probe.sdk.client.ids import _id_ref, is_new_slug, to_kebab_slug
from probe.sdk.client.resources.runs.allow_file import AllowedFile, HeldList, RunRecords, SkippedFile, allow_file, fetch_held_list, skip_file
from probe.sdk.client.resources.runs.logs import LogsResource
from probe.sdk.client.resources.runs.ordering import DEFAULT_ORDER, parse_run_order
from probe.sdk.client.resources.runs.listing import RECENT_ORDER
from probe.sdk.client.resources.runs.table import RunTable
from probe.sdk.client.resources.projects.experiment_locator import _walks_once
from probe.sdk.delivery.ops.awaited import skip_held_slug_checks_in
from probe.sdk.client.resources.runs.home import (
    ProjectFromEnv,
    explain_missing_home,
    HomeWaitsForFiler,
    find_missing_home,
    mark_home_source,
    print_notice,
    resolve_run_home,
    _say,
)


def _watch_for_preemption(run: Run) -> None:
    """Hand a process-bound handle to the cloud preemption notice watcher (`run/launch/preempt_notice`).
    Never raises."""
    try:
        from ....run.launch.preempt_notice import start_preempt_notice_watcher

        start_preempt_notice_watcher(run)
    except Exception:  # noqa: BLE001 -- a run never fails to open over this
        pass


def _get_run_creates(client: Any) -> threading.local:
    """``client``'s per-thread record of the run create it sent last."""
    slots = client.__dict__.get("_run_creates")
    if slots is None:
        slots = client.__dict__.setdefault("_run_creates", threading.local())
    return slots


class RunsMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    @property
    def _last_run_create(self) -> dict | None:
        """The run create this thread last sent through this client (`_create_idempotently`), never another thread's:
        two inits sharing one client each read their own (review of PR #6925, finding 8)."""
        return getattr(_get_run_creates(self), "last", None)

    @_last_run_create.setter
    def _last_run_create(self, record: dict | None) -> None:
        _get_run_creates(self).last = record

    def _wrap_run(
        self,
        data: dict,
        *,
        heartbeat: bool,
        attached: bool = False,
        session_id: str | None = None,
        lease: dict | None = None,
        lease_registered: bool = False,
        lease_protocol: str | None = None,
        should_start_beat: bool = True,
    ) -> Run:
        """``should_start_beat`` off: a process-bound handle whose beat its caller starts once it knows the lease (a
        producer's no-request attach, `attach_run_without_request`)."""
        run_id = refs.get_run_id(str(data["id"]))
        if run_id is not None and run_id != data["id"]:
            data = {**data, "id": run_id}  # one spelling: its queued writes are found by it (`outbox drain --run`)
        run = Run(self, data)
        save_spill_url(run, data)  # T9.24: a run-open answer's spill URL, kept before any read replaces the row
        run._lease_registered = lease_registered
        # Which rules the run follows, as far as this process knows: `leases`
        # for a create that carried the lease, else unknown until a lease beat
        # answers (an unknown protocol closes the pre-2.8 way).
        run._lease_protocol = lease_protocol
        # The writer session BEFORE the beat starts: a lease beat names it, and
        # 2.2's writer-gone report and the capture record carry the same id.
        if session_id is not None:
            run.session_id = str(session_id)
        # 2.8: this handle writes under a lease (its beats and its close go to
        # /writers/{session}); None keeps the run-level heartbeat.
        run._lease = lease
        # The OOM count at open, for a wrapper's `finish(exit_code=-9)` (`_status_for_exit`).
        from ....run.launch.oom import OomCounter

        run._oom_counter = OomCounter()
        # 0205. Marks every beat this handle sends as coming from inside the
        # work. Set only by the env-attach path; a launcher's handle leaves it
        # False so its beats keep the run live without claiming the job itself
        # ever reported.
        run.attached = attached
        # A handle minted here is presumed to live and die with this process, so
        # it beats by default and the server's reaper can flip it to 'crashed'
        # when the process dies. Pass heartbeat=False when the run is DETACHED —
        # created here but executed and finished from somewhere else (CLI
        # `run start`, the miles exporter) — because beating briefly and then
        # going silent gets a legitimately-running run reaped.
        #
        # `heartbeat` also decides which tier of the auto-update run lock applies,
        # and it is exactly the right question: a run that lives and dies with
        # this process can hold an flock the kernel releases on death, while a
        # detached one has no process to hold anything and needs a renewable
        # lease. This is the single construction boundary, so every path that
        # opens a run — client.run(), probe.init(), a directly built handle —
        # is covered by it.
        run._hold_run_lock(process_bound=heartbeat)
        if heartbeat:
            # OUTSIDE `probe.init()`'s retry budget (plan 2.5): where a thread
            # inherits its creator's context (free-threaded 3.14), a beat thread
            # started inside it would carry init's deadline for the whole run.
            with without_patience():
                if should_start_beat:
                    run.start_heartbeat(attached=attached)
                # This machine's cloud may reclaim it: watch for the notice (its own thread, never blocks).
                _watch_for_preemption(run)
        # Every run open in this process counts when deciding whether spawned
        # workers may be bound to one (lineage plan 3, F5): a second run --
        # recording or not -- and a worker's reads belong to neither for sure.
        from ....run.launch import open_runs as _open_runs

        _open_runs.opened(run)
        return run

    @staticmethod
    def _opened(run: Run) -> Run:
        """Tell this session's Probe daemon a run just opened (R3.1).

        Every create door ends here, so `probe.init()`, `Client.run()`, `probe
        run start`, `probe exec`, children and forks all announce, exactly once.
        Fire-and-forget: no daemon, no session or any error changes nothing."""
        from ....diagnostics import mark_run_opened_during
        from ....run.launch import daemon_channel

        # Created maybe inside an `except` (a retry wrapper): that error is not this run's death.
        mark_run_opened_during(run)
        daemon_channel.run_started(getattr(run, "data", None))
        return run

    @_walks_once
    def run(
        self,
        *,
        experiment: str | None = None,
        question: str | None = None,
        name: str | None = None,
        project: str | ProjectFromEnv | None = None,
        experiment_name: str | None = None,
        on_conflict: str | Rewind = "auto",
        hw: bool | None = None,
        snapshot: bool | None = None,
        # Named here rather than left to `**run_kw`. They ALWAYS worked through it
        # -- `_run_impl` splats run_kw straight into `create_run` -- but appeared in
        # no signature, so the only way to learn the door existed was to read
        # `create_run`. Fleet-wide that showed up as one organic hand-declared
        # lineage relation in the whole history, and six runs that wrote
        # `parent_run_id` into `foreign_keys` instead, where no query can follow it.
        parent_run_id: str | None = None,
        parent_relation: str | None = None,
        capture_reads: bool | None = None,
        outputs: str | os.PathLike | None = None,
        capture_outputs: bool | None = None,
        intent: str | None = None,
        ignore: str | list[str] | tuple[str, ...] | None = None,
        workspace: str | None = None,
        started_at: str | datetime | None = None,
        run_type: str | None = None,
        total_steps: int | None = None,
        key_metrics: Sequence[str] | None = None,
        stage: str | None = None,
        hidden: bool | None = None,
        email_alerts: bool | None = None,
        notes: str | None = None,
        keep_secrets: str | None = None,
        **run_kw,
    ) -> Run:
        """Open a run — full resolution/creation/``on_conflict`` semantics in
        ``client/resources/runs/DESIGN.md`` ("Opening a run"). ``workspace`` (a slug or an id) is where a
        NEW project is filed; without it, this computer's workspace (``probe
        workspace use``, ``PROBE_WORKSPACE``). A team with several workspaces and
        none set files into your home workspace, and raises ``WorkspaceRequired``
        before anything is created when you have none. ``started_at`` (ISO 8601 with an
        offset, or an aware datetime) is a re-logged past run's real start; close it with
        ``run.set_status(status, ended_at=...)``. ``run_type`` says what the run is: ``"sft"`` for supervised
        fine-tuning, ``"rl"`` for RL training or an agent eval (its RL tabs), ``"general"`` for anything else;
        omitted, the run reads ``general`` until RL data marks it. ``total_steps`` is the step of the run's last
        logged point (its progress reads ``current/total``); a trainer integration fills it when it knows its own count. ``hidden=True``
        keeps a new run out of the dashboard's run lists and ``email_alerts=False`` emails no one about it (its agent
        still hears); both are set only when this call creates the run, never on a resume. ``key_metrics``
        (``[kind:]key`` names, at most 12) pins those metrics for this run type in the project unless a person saved
        its list; it needs ``run_type`` (else one warning and nothing is pinned). ``notes`` is free text a later
        reader needs (a caveat: "the eval set overlaps train"); it is sent only when this call creates the run: a
        resume keeps the run's notes, and a join of ``PROBE_RUN_ID`` ignores it with a warning, so ranks and
        relaunches never overwrite a person's. ``keep_secrets="<why>"`` (or ``PROBE_KEEP_SECRETS``) stores this
        run's text exactly as sent where a check would hide what looks like a key; the reason is recorded, so it must
        not hold the key itself. ``hw=True`` (or ``PROBE_HW=1``) also
        starts the opt-in hardware collector when this process is the
        node-local leader. Best-effort by contract: a broken collector never
        touches the run (agent/src/probe/sdk/hardware/DESIGN.md). ``snapshot``
        controls the open-time auto-snapshot: ``None`` follows
        ``PROBE_AUTO_SNAPSHOT`` (default on), ``False`` skips, ``True`` forces. ``stage`` is the key of the
        project plan's step this run serves (``probe plan show``); an experiment this call creates gets it as its
        default. It never stops the run opening: an unknown key or an older server warns once.

        Output capture (D17, :mod:`probe.sdk.capture.outputs`): a run this process owns
        captures what it writes to the working directory -- or to ``outputs``,
        for runs that share a folder -- and everything it prints, when it
        closes. ``capture_outputs=False`` (or ``PROBE_CAPTURE_OUTPUTS=0``) opts
        out. A detached run (``heartbeat=False``, ``awaiting_attach``) captures
        nothing: this process is not the work.

        Every run has a home, found by slug or id, never by name. A new ``project`` slug
        creates the project (kind ``general``); an ``experiment`` is created only with
        ``question=``. With no ``project`` (or ``project=probe.FROM_ENV``) it opens in
        ``PROBE_PROJECT``, else this session's project (``probe session project``), else
        ``probe project use`` (``home.py``); with none set, in a chat the Probe daemon (or an inline
        agent) files, it opens at once and waits in the outbox for the chat's project; else it asks
        the person at a terminal, or raises ``ProjectRequired`` with the fix before any request. ``intent`` is free
        text saying what the run is meant to show; it rides in the run's
        ``metadata.intent``, and the daemon files and describes the run by it. Joining ``PROBE_RUN_ID``,
        ``intent`` and ``description`` fill a run that has none; another text stays, with a warning.

        ``ignore`` adds gitignore-style patterns to the ``.probeignore`` file at
        the git toplevel and to ``PROBE_IGNORE`` (plan (n)): matching files are
        left out of code capture, output capture and read capture. It only
        excludes -- a credential stays withheld whatever it says -- and an
        explicit ``log_artifact`` or ``snapshot(include=...)`` still wins.
        Inside a ``probe exec`` child (``probe.init(ignore=...)`` joining the
        launcher's run) the patterns reach the launcher's read and output
        capture, but not its code snapshot, taken before the child started:
        put those in ``.probeignore`` or ``PROBE_IGNORE`` (it warns).
        """
        refuse_attach_arguments("client.run", {**run_kw, "on_conflict": on_conflict}, JoinAdvice.CLIENT)
        drop_attach_arguments("client.run", run_kw)
        self._mark_run_process()
        # This process is doing a researcher's run: the scrubber may cache
        # (plan (k); off in every multi-tenant process, see redaction.py).
        from .... import redaction as _redaction

        _redaction.enable_scrub_cache()
        if run_kw.get("metadata") is not None:
            run_kw["metadata"] = to_metadata(run_kw["metadata"])
        if intent is not None:
            if not isinstance(intent, str) or not intent.strip():
                raise errors.BadArgument(
                    argument="intent", message="intent= is empty. Say what this run is meant to show, or drop it."
                )
            run_kw["metadata"] = {**(run_kw.get("metadata") or {}), "intent": intent.strip()}
        if run_kw.get("config") is not None:
            # Plan (c): coerce at the door too, so the retry detection in
            # `_run_impl` compares the config the server will store, not the
            # Namespace or DictConfig it was built from.
            run_kw["config"] = _coerce.to_config(run_kw["config"])
        if started_at is not None:
            # Checked before any request, so a bad time creates no project either.
            started_at = to_iso_time(started_at, label="started_at")
        if run_type is not None:
            # Checked before any request, so a typo creates no project either.
            run_kw["run_type"] = to_run_type(run_type)
        if total_steps is not None:
            run_kw["total_steps"] = to_total_steps(total_steps)
        if hidden is not None:
            run_kw["hidden"] = bool(hidden)
        if email_alerts is not None:
            run_kw["email_alerts"] = bool(email_alerts)
        pinned = to_key_metrics(key_metrics) if key_metrics is not None else None
        if stage is not None:
            run_kw["stage"] = stage
        if ignore is not None:
            # Checked before the run exists, so a bad value opens nothing.
            from ....recording_rules import recording_rules as _ignore

            try:
                ignore = _ignore.normalize(ignore)
            except ValueError as exc:
                raise errors.BadArgument(str(exc), argument="ignore") from None
        with use_run_reason(keep_secrets, surface=self.transport.surface):
            handle = self._open_run_past_held_home(
                dict(
                    snapshot=snapshot,
                    ignore=ignore,
                    experiment=experiment,
                    question=question,
                    name=name,
                    project=project,
                    experiment_name=experiment_name,
                    on_conflict=on_conflict,
                    workspace=workspace,
                    # Only forwarded when set: `_run_impl` splats run_kw into `create_run`,
                    # and an unconditional `parent_run_id=None` would make every ordinary
                    # run look like it declared a null parent.
                    **({"parent_run_id": parent_run_id} if parent_run_id is not None else {}),
                    **({"parent_relation": parent_relation} if parent_relation is not None else {}),
                    **({"started_at": started_at} if started_at is not None else {}),
                    **({"notes": notes} if notes is not None else {}),
                    **run_kw,
                ),
            )
        if getattr(handle, "is_deferred", False):
            return handle  # behind its home's pending create: it records into the outbox until that lands
        if pinned is not None:
            handle._send_key_metrics(pinned, run_type=run_kw.get("run_type"))
        from probe.sdk.hardware import wiring as hw_integration

        warn_if_not_kept(self, handle.id)
        # The run is open. What follows is best-effort capture, never part of
        # opening it, so it is carved out of `probe.init()`'s retry budget.
        with without_patience():
            # A hand-off launcher is not the work: its job samples its own machine when it joins (unless hw=True).
            hw_flag = False if hw is None and run_kw.get("awaiting_attach") else hw
            handle._hw_monitor = hw_integration.maybe_start(self, handle, hw_flag)
            hw_integration.watch_checkpoint_disk(self, handle, hw_flag)
            # Read capture is on by default only through `probe.init()`, where the
            # process IS the run's work. Here it is an explicit opt-in: a CLI or a
            # service opening runs on someone's behalf must not record its own
            # config reads as the run's inputs.
            if capture_reads:
                from ....capture import lineage as _inputs

                _inputs.start(
                    handle.id,
                    capture_reads=True,
                    capture_outputs=capture_outputs,
                    client=self,
                    ignore=handle._ignore_rules(),
                )
            if run_kw.get("heartbeat", True) and not run_kw.get("awaiting_attach"):
                handle._start_capture(outputs=outputs, capture_outputs=capture_outputs)
        return handle

    def _open_run_past_held_home(self, run_arguments: dict) -> Run:
        """`_run_impl`, through `open_past_held_home` unless its caller already is (`probe.init`, `probe exec`): a
        direct `Client.run` or `probe run start` opens deferred behind its home's pending create, as init does
        (review of #6849 R5-4)."""

        def open_live() -> Run:
            return self._run_impl(**run_arguments)

        if _can_defer_held_home.get():
            return open_live()
        # This open's own create, never an earlier run's: a landed one would make `is_deferrable` refuse (#6859 PR5-F).
        self._last_run_create = None
        from ....delivery.offline.deferred import open_deferred_run

        # `auto` is the default, as `probe.init`'s unnamed one (with an `external_id` it still cannot wait).
        deferred = {k: v for k, v in run_arguments.items()
                    if k not in ("snapshot", "ignore") and not (k == "on_conflict" and v == "auto")}
        return open_past_held_home(self, open_live, lambda waits_for: open_deferred_run(
            dict(deferred), client=self, sent=None, waits_for=waits_for))

    @skip_held_slug_checks_in  # its home's held create is settled first (`settle_held_home`)
    def _run_impl(
        self,
        *,
        experiment: str | None = None,
        question: str | None = None,
        name: str | None = None,
        project: str | ProjectFromEnv | None = None,
        experiment_name: str | None = None,
        on_conflict: str | Rewind = "auto",
        snapshot: bool | None = None,
        ignore: str | list[str] | tuple[str, ...] | None = None,
        workspace: str | None = None,
        **run_kw,
    ) -> Run:
        """Open a run inside an experiment or straight under a project. Resolution,
        ``question=``, ``on_conflict`` and ``snapshot``: DESIGN.md."""
        # No project named (or FROM_ENV): PROBE_PROJECT, this session's project, `probe project use` (home.py).
        home = resolve_run_home(project, experiment, self.settings, question=question)
        project, experiment = home.project, home.experiment
        _check_run_arguments(on_conflict, experiment, question, project or home.is_from_env, experiment_name)
        if home.source is None:
            # Still none: the person's pick (asked), the daemon's (waited for), or
            # ProjectRequired. Waiting on them is not waiting on the server: init's budget stands still.
            with pause_patience():
                home = find_missing_home(self, home=home, is_hand_off=bool(run_kw.get("awaiting_attach")))
            project, experiment = home.project, home.experiment
        if not experiment:
            # Before a new project is created for it: a project-direct run joins no group.
            _refuse_group_without_experiment(run_kw, "a project-direct run")
        self.ensure_authenticated()
        mark_home_source(home, run_kw)
        settle_held_home(self, project, experiment)
        with explain_missing_home(home):
            project_row = self._resolve_run_project(project, experiment, question, workspace, run_kw)
        project_id = project_row["id"] if project_row is not None else None
        # Outside: a session home is only a project, so an experiment the run named and
        # mistyped is that name's error, never "this session's project home was not found".
        exp = None if not experiment else self._resolve_run_experiment(
            experiment, experiment_name, question, project, project_id, run_kw
        )
        if exp is None:
            # Project-direct (0054): the run attaches straight to the project.
            _refuse_group_without_experiment(run_kw, "a project-direct run")
            self._maybe_attach_retry_parent(run_kw, project_id=project_id)
            handle = self._create_run_with_policy(
                lambda kw, nm: self.create_project_run(project_id, nm, **kw),
                run_kw,
                name,
                on_conflict,
                experiment_id=None,
                project_id=project_id,
                home_project_id=project_id,
            )
            print_notice(home, (project_row or {}).get("slug"))
            self._maybe_auto_snapshot(handle, snapshot, ignore)
            return handle
        self._maybe_attach_retry_parent(run_kw, experiment_id=exp["id"])
        handle = self._create_run_with_policy(
            lambda kw, nm: self.create_run(exp["id"], nm, project_id=exp.get("project_id"), **kw),
            run_kw,
            name,
            on_conflict,
            experiment_id=exp["id"],
            project_id=None,
            home_project_id=exp.get("project_id"),
        )
        print_notice(home, exp.get("slug"))
        self._maybe_auto_snapshot(handle, snapshot, ignore)
        return handle

    def _resolve_run_project(
        self,
        project: str | None,
        experiment: str | None,
        question: str | None,
        workspace: str | None,
        run_kw: dict,
    ) -> dict | None:
        """The project a run opens under. A new slug creates it (R23), unless an existing
        experiment is named beside it, which a new project cannot hold (DESIGN.md)."""
        # A project named by an id must exist: never created, whatever `question=` says.
        by_id, slug = self._project_named(project) if project else (None, None)
        known = None
        # Refuse an uncreatable experiment slug BEFORE ensure_project commits a parent,
        # else a refused experiment leaves an orphan project behind.
        if experiment and question is not None:
            # Read-only: the project may not exist yet (ensure_project below
            # creates it), and then the lookup is tenant-wide.
            known = by_id or (self.resolve_project(slug) if slug else None)
            if (
                self.resolve_experiment(experiment, project_id=known["id"] if known else None)
                is None
            ):
                if known is None and not _id_ref(experiment) and not is_new_slug(experiment):
                    # The server would refuse it only after the new project exists (D25).
                    raise errors.ValidationError(
                        f"{experiment!r} is not a slug: a new experiment slug is lowercase words "
                        f"joined by '-', like {to_kebab_slug(experiment) or 'lr-sweep'!r}. Nothing was created."
                    )
                self._guard_creatable("experiment", experiment)
        if not project:
            return None
        if by_id is not None:
            return by_id
        if experiment and question is None:
            # The experiment must exist, so it is filed elsewhere: say so, create nothing.
            return self.resolve_or_raise("project", slug)
        found = known if experiment else self.resolve_project(slug)
        if found is not None:
            return found
        # A new slug is created, kind `general`, near-typos refused; `workspace` files it. Said
        # aloud: a slug that is a typo but no near miss would otherwise make a project unseen.
        created = self.ensure_project(
            slug,
            authored_by=run_kw.get("authored_by"),
            **({"workspace_id": workspace} if workspace else {}),
        )
        _say_created_project(slug)
        say_missing_text(NamedKind.PROJECT, created)
        return created

    def _resolve_run_experiment(
        self,
        experiment: str,
        experiment_name: str | None,
        question: str | None,
        project: str | None,
        project_id: str | None,
        run_kw: dict,
    ) -> dict:
        """The experiment a run opens in; created only with ``question=`` (DESIGN.md)."""
        if question is not None:
            exp = self.ensure_experiment(
                experiment,
                experiment_name,  # never the slug as a name (DESIGN.md)
                question=question,
                project_id=project_id,
                authored_by=run_kw.get("authored_by"),  # inherits the run's authorship
                stage=run_kw.get("stage"),  # a fresh experiment's default stage (R9)
            )
        else:
            exp = self.resolve_or_raise("experiment", experiment, project_id=project_id)
        # A project that is not the experiment's own is a mistake, not a no-op.
        if project_id and exp.get("project_id") not in (None, project_id):
            raise errors.ValidationError(
                f"experiment {experiment!r} is not in project {project!r}. "
                "Drop the project argument, or name the one it actually belongs to."
            )
        return exp

    @staticmethod
    def _maybe_auto_snapshot(handle: Run, snapshot: bool | None, ignore: Any = None) -> None:
        """Auto-snapshot hook for ``run()`` (design D3). ``snapshot=None``
        follows ``PROBE_AUTO_SNAPSHOT`` (default on); best-effort like
        ``execute()``'s hook -- failure warns rather than losing the run.
        Capture is never a gate, opt-in or otherwise (maintainer decision
        2026-08-06).

        Also where every freshly opened handle takes its ``ignore=`` patterns
        (plan (n)): all three ways `_run_impl` opens a run pass through here,
        and the snapshot below must already honour them."""
        handle._set_ignore(ignore)
        auto = (
            snapshot
            if snapshot is not None
            else (os.environ.get("PROBE_AUTO_SNAPSHOT", "1") != "0")
        )
        if auto:
            try:
                # Best-effort capture is not part of opening the run: carved out
                # of `probe.init()`'s retry budget (plan 2.5), so it keeps its
                # own timeouts however long the create took.
                with without_patience():
                    # In-process: THIS interpreter is the env. No network on this thread:
                    # everything is queued, the record POSTed off it (`_snapshot_at_open`).
                    handle._snapshot_at_open()
            except Exception as exc:
                # Not `warnings.warn`: under `-W error` that would fail the run.
                safe_warn.warn(
                    f"auto-snapshot failed; run continues uncaptured: {exc}",
                    stacklevel=2,
                )


class RunsResource(Resource):
    """`client.runs`: typed run reads. A listed run is `RunDetailOut` (`RunListRowOut` with `latest_metrics`), or
    `RunListLightOut` / `RunListLightRowOut` with `view="light"`; one run is `RunPageDetailOut`."""

    __slots__ = ()

    def get(self, run_id: str) -> RunPageDetailOut:
        """One run as `GET /v1/runs/{run}` serves it (`Client.get_run`)."""
        return self._to_model(RunPageDetailOut, self._client.get_run(run_id))

    def list(self, **filters: Any) -> Page:
        """A page of runs: `Client.list_runs`'s keywords (`project_id=`, `filter=`, `order=`, `latest_metrics=`,
        `view=`, `limit=`, `cursor=`, ...), its items typed by `view` and `latest_metrics`."""
        page = self._client.list_runs(**filters)
        return self._to_typed_page(_get_row_model(filters), page)

    def iter(self, **filters: Any) -> Iterator[RunDetailOut | RunListRowOut | RunListLightOut | RunListLightRowOut]:
        """Every run `list` would list with these filters, walking every page (`Client.iter_runs`). Creation orders
        can stream. Other orders collect the matching rows and sort them before yielding the first."""
        model = _get_row_model(filters)
        for row in self._client.iter_runs(**filters):
            yield self._to_model(model, row)

    def count(self, **filters: Any) -> RunCountsOut:
        """How many runs `list` would list with these filters, in all and per status (`Client.count_runs`)."""
        return self._to_model(RunCountsOut, self._client.count_runs(**filters))

    def table(self, **filters: Any) -> RunTable:
        """Every run `iter` yields with these filters as a `RunTable`: `.rows`, and `.to_pandas()` with columns
        `id, name, status, created_at, config.<path>..., metric.<key>...` (the keys of `latest_metrics=[...]`)."""
        return RunTable(rows=builtins.list(self.iter(**filters)))

    def list_timeline_events(
        self,
        run_id: str,
        *,
        event_type: str | None = None,
        parent_event_id: str | None = None,
        step_from: int | None = None,
        step_to: int | None = None,
        limit: int | None = None,
    ) -> builtins.list[TimelineEventOut]:
        """A run's timeline (`Client.run_timeline_events`): what it sent, then the `run`, `machine` and `checkpoint` events
        the server adds."""
        rows = self._client.run_timeline_events(
            run_id, event_type=event_type, parent_event_id=parent_event_id, step_from=step_from,
            step_to=step_to, limit=limit,
        )
        return self._to_models(TimelineEventOut, rows)

    def get_timeline_event(self, event_id: str) -> TimelineEventOut:
        """`Client.get_timeline_event` as a `TimelineEventOut`."""
        return self._to_model(TimelineEventOut, self._client.get_timeline_event(event_id))

    def get_bundle(
        self, run_id: str, *, source_read_contract: str | None = None, include: str | None = None
    ) -> RunBundle:
        """`Client.run_bundle` as a `RunBundle`."""
        return self._to_model(
            RunBundle,
            self._client.run_bundle(run_id, source_read_contract=source_read_contract, include=include),
        )

    def get_reproduction(self, run_id: str) -> RunReproduce:
        """`Client.run_reproduce` as a `RunReproduce`."""
        return self._to_model(RunReproduce, self._client.run_reproduce(run_id))

    def get_readme(self, run_id: str) -> ProjectReadmeOut:
        """`Client.get_run_readme` as a `ProjectReadmeOut`."""
        return self._to_model(ProjectReadmeOut, self._client.get_run_readme(run_id))

    def get_sandbox_diff(
        self, run_id: str, trial: str, *, should_include_unchanged: bool | None = None, path_prefix: str | None = None,
        cursor: str | None = None, limit: int | None = None,
    ) -> SandboxDiffResult:
        """`Client.get_sandbox_diff` as a `SandboxDiffResult`."""
        return self._to_model(SandboxDiffResult, self._client.get_sandbox_diff(
            run_id, trial, should_include_unchanged=should_include_unchanged, path_prefix=path_prefix, cursor=cursor, limit=limit))

    def get_sandbox_file(self, run_id: str, trial: str, path: str, *, phase: str | None = None) -> SandboxFileContent:
        """`Client.get_sandbox_file` as a `SandboxFileContent`."""
        return self._to_model(SandboxFileContent, self._client.get_sandbox_file(run_id, trial, path, phase=phase))

    def get_lineage(self, run_id: str) -> RunLineage:
        """`Client.run_lineage` as a `RunLineage`."""
        return self._to_model(RunLineage, self._client.run_lineage(run_id))

    def list_writers(self, run_id: str) -> builtins.list[WriterOut]:
        """`Client.list_writers` as `WriterOut`s."""
        return self._to_models(WriterOut, self._client.list_writers(run_id))

    def allow_file(
        self, run: str, path: str, *, why: str | None = None, cwd: str | None = None, is_this_run_only: bool = False
    ) -> AllowedFile:
        """Upload one file run ``run`` held back as a possible key (code or output), with ``why`` recorded, and pin a
        code file's bytes for later runs: in `.probeallow` when it is committed, else in the clone's own
        `.git/info/probeallow` (`allow_file.allow_file`; `probe run allow-file`)."""
        return allow_file(self._client, run, path, why=why, cwd=cwd, is_this_run_only=is_this_run_only)

    def skip_file(self, run: str, path: str, *, why: str | None = None) -> SkippedFile:
        """Leave a file run ``run`` held back out for good, with nothing sent (`allow_file.skip_file`; `probe run
        allow-file --skip`)."""
        return skip_file(self._client, run, path, why=why)

    def get_held_files(self, run: str, *, should_list_kept: bool = False) -> HeldList:
        """The files run ``run`` held back as possible keys, code and outputs, and those let through or left out since.
        ``should_list_kept``: every file sent with a reason too, though no capture held it or an older SDK sent it."""
        records = RunRecords(self._client, {"id": run})
        row = records.find_snapshot_row() or {}
        held = fetch_held_list(self._client, records, row.get("meta") or {}, should_list_added=should_list_kept)
        if should_list_kept:
            held.add_kept_outputs(self._client.list_run_artifacts(run, prefix="outputs") or [])
        return held

    @property
    def logs(self) -> LogsResource:
        """A run's printed output: `client.runs.logs.get(run)` is a `RunLogOut`."""
        return LogsResource(self._client)

from probe.sdk.client.resources.runs.reopen.conflict import Rewind  # noqa: E402 -- pieces need each other; the front door loads this one first


def _check_run_arguments(
    on_conflict: str | Rewind,
    experiment: str | None,
    question: str | None,
    project: str | bool | None,
    experiment_name: str | None,
) -> None:
    """Refuse argument combinations ``run()`` cannot honour, before any request. ``project``
    is truthy when one is named or the defaults will supply it (no project named, D1)."""
    if not isinstance(on_conflict, Rewind) and on_conflict not in (
        "auto",
        "error",
        "supersede",
        "resume",
    ):
        raise errors.BadArgument(
            argument="on_conflict", message=f'on_conflict={on_conflict!r} is not a policy. Use "auto" '
            '(resume a dead incumbent, else 409), "resume" (demand it), '
            '"supersede" (retry lineage under a fresh -rN external_id), '
            '"error" (the bare 409), or probe.Rewind(step=N) — resume '
            "from an earlier checkpoint, overwriting the run's record "
            "from step N onward (0185)."
        )
    if experiment_name is not None and question is None:
        raise errors.BadArgument(
            argument="experiment_name", message="experiment_name only titles an experiment run() CREATES, and "
            "creation needs a question. Pass question=, or rename an "
            "existing experiment with update_experiment()."
        )
    if question is not None and not experiment:
        raise errors.BadArgument(
            argument="question", message="question= creates an experiment, so it needs an experiment "
            "slug. A project-direct run has no experiment to hold one."
        )
    if question is not None and not project:
        raise errors.BadArgument(
            argument="question", message="creating an experiment needs a project. Set PROBE_PROJECT, or pass "
            "project=\"<slug>\" (a new slug creates the project)."
        )
    if question is not None and not str(question).strip():
        # `question=args.question or ""` lands here; an empty string once committed a
        # PROJECT before failing on the experiment (DESIGN.md).
        raise errors.BadArgument(
            argument="question", message="question= is empty. Creating an experiment needs one that says "
            "something: what do you expect this to show? Pass a real "
            "question, or drop the argument to open an existing experiment."
        )


def _say_created_project(slug: str) -> None:
    """One stderr line for a project a run's new slug created (R23); never raises."""
    try:
        print(f"probe: created project {slug} for this run (kind general)", file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


def _refuse_group_without_experiment(run_kw: dict, who: str) -> None:
    """Run groups are experiment-anchored: refuse a group on a run with no experiment."""
    if run_kw.get("group_id") is not None:
        raise errors.BadArgument(
            argument="group_id", message="a group needs an experiment: run groups are "
            f"experiment-anchored, so {who} cannot join "
            "one. Name the experiment or drop the group."
        )
    run_kw.pop("group_id", None)


def _get_row_model(filters: dict) -> type[BaseModel]:
    """The row model `GET /v1/runs` answers for these keywords: light or full, with `latest_metrics` or not (an
    ordered `iter` by a metric asks for it). An order only the server ranks (`-steps`, `metric_at...`) asks for no
    metrics, but each row carries the number it was ranked by (`order_value`), which only the row models keep:
    `list` answers its page, and `iter` refuses it itself."""
    order = filters.get("order")
    is_ranked_row = bool(filters.get("latest_metrics")) or _is_local_metric_order(order) or _is_server_order(order)
    if filters.get("view") == "light":
        return RunListLightRowOut if is_ranked_row else RunListLightOut
    return RunListRowOut if is_ranked_row else RunDetailOut


#: The orders only the server ranks whose rows carry the number they were ranked by (twin: `_SHOWN_VALUE_FIELDS` in
#: app/runs/listing/ordering.py); `started_at`, `ended_at` and the SDK's own orders carry none.
_VALUE_ORDER_FIELDS = frozenset({"steps", "duration_s"})
_VALUE_ORDER_PREFIXES = ("metric_at.", "metric_min.", "metric_max.")


def _is_server_order(order: str | None) -> bool:
    """Whether only the server ranks by `order` and says each row's ranked number (`order_value`): `steps`,
    `duration_s`, `metric_at.<key>@<step>`, `metric_min.<key>`, `metric_max.<key>`, either direction."""
    name = (order or "").removeprefix("-")
    return name in _VALUE_ORDER_FIELDS or name.startswith(_VALUE_ORDER_PREFIXES)


def _is_local_metric_order(order: str | None) -> bool:
    """Whether `iter` sorts by a metric here (`metric.<key>`), so its rows carry `latest_metrics`."""
    if order in (None, "", DEFAULT_ORDER, RECENT_ORDER):
        return False
    try:
        return parse_run_order(order).metric_key is not None
    except ValueError:
        return False


# -- a home whose create is pending in this outbox (review of #6849 R4-1, R4-2, R5) ---------------------------

#: True inside `open_past_held_home`: its caller opens the run deferred behind a pending create (`HeldHomeWaits`).
_can_defer_held_home: ContextVar[bool] = ContextVar("probe_held_home_deferrable", default=False)


class HeldHomeWaits(errors.WaitsInOutbox, errors.TransportError):
    """`Client.run`'s project or experiment slug is free and its create is still pending here: the caller opens the
    run deferred behind that create (`open_past_held_home`). A run that cannot wait meets it as Probe not answering:
    a `TransportError` marked unreachable, as a "Probe is down, retry" wrapper catches (review of #6849 R6-5)."""

    def __init__(self, message: str):
        super().__init__(message)
        setattr(self, "unreachable", True)  # `TransportError`'s own flag, as `held_creates.HeldSlugUnsent` sets it


def open_past_held_home(client: Any, open_live: Callable[[], Any], open_deferred: Callable[[str], Any]) -> Any:
    """``open_live()`` (a `Client.run`); on `HeldHomeWaits`, ``open_deferred(why)``, the run deferred behind that
    create. A run that cannot wait (`is_deferrable`, a `ValidationError`) gets `HeldHomeWaits` back, which its caller
    meets as Probe not answering (defer, or offline): never a second create of the slug (R5-6)."""
    from ....delivery.offline.deferred import is_deferrable

    token = _can_defer_held_home.set(True)
    try:
        return open_live()
    except (HeldHomeWaits, HomeWaitsForFiler) as held:
        if not is_deferrable(held, client):
            raise
        try:
            with without_patience():
                return open_deferred(str(held))
        except errors.ValidationError as why:
            if isinstance(held, HomeWaitsForFiler):  # no project and no way to wait for one: the fix, as before B4
                raise errors.ProjectRequired(f"{held.refusal} (This run cannot wait for it: {why}.)") from None
            raise held from None  # an `on_conflict`, a hand-off or a keyword a queued create cannot carry
    finally:
        _can_defer_held_home.reset(token)


def settle_held_home(client: Any, project: Any, experiment: Any) -> None:
    """Before `Client.run` looks its home up: each slug it names whose create is pending here is sent now
    (`held_creates.send_held_create`). Landed, refused or set aside: the slug is looked up live, as online. Still
    pending: Probe's own slug takes the run, said once; a free one raises `HeldHomeWaits`. Never a second create of a
    pending slug (R5-6)."""
    journal = getattr(client, "journal", None)
    if journal is None:
        return
    from ....delivery.ops.awaited import EXPERIMENT, PROJECT

    for ref, kinds in ((project, PROJECT), (experiment, EXPERIMENT)):
        slug = _get_slug(ref)
        if slug:
            _settle_create(client, journal, slug, kinds)


def _get_slug(ref: Any) -> str | None:
    """The slug a run's project or experiment ref names, or None for an id (`Client._project_named`)."""
    if not isinstance(ref, str) or not ref:
        return None
    if ref.startswith("slug:"):
        return ref[len("slug:"):]
    return None if _id_ref(ref) else ref


def _settle_create(client: Any, journal: Any, slug: str, kinds: tuple[str, ...]) -> None:
    from ....delivery.ops.awaited import CreateStanding, get_held_create_line
    from ....delivery.ops.held_creates import is_slug_taken, send_held_create

    sent = send_held_create(client, journal, slug, kinds)
    if sent is None or sent.standing is CreateStanding.SET_ASIDE:
        return  # none pending, or set aside now: it holds nothing (its set-aside line says why)
    kind = kinds[0]
    if sent.standing is CreateStanding.REFUSED:
        # Refused as it was sent now: said this once; a create settled before holds nothing and says nothing.
        where = f"the existing {kind} {slug}" if is_slug_taken(client, slug, kinds) else f"{kind} {slug}, made now"
        _say(f"probe: your queued create of {kind} {slug} was refused (op {sent.op_id}), so this run went to {where}; "
             f"`probe outbox discard {sent.op_id}` drops the refused create")
        return
    if not sent.is_pending:
        return  # landed: the slug is ours
    line = (get_held_create_line(journal, slug, kinds) or (sent.op_id, "waits in the outbox to be created"))[1]
    if not sent.is_unreachable and is_slug_taken(client, slug, kinds):
        _say(f"probe: your create of {kind} {slug} {line}; Probe already has {slug}, so this run went to the "
             "existing one")
        return
    raise HeldHomeWaits(f"{kind} {slug} {line}")
