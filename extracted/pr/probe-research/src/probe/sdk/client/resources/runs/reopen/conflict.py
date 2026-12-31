"""ReopenConflictMixin, Client's methods: the on_conflict policy: create, resume or rewind an
incumbent run, with writer leases and attach jitter (twin: app/runs)."""

from __future__ import annotations
import os
import socket
import sys
import uuid
from dataclasses import dataclass
from typing import Any

from probe.generated.enums import RunStatus
from ..... import agent_session

from ..... import errors
from ......foundation.process_rank import read_process_rank
from ......foundation.safe_warn import safe_warn as _diagnostics


# Late import to avoid a cycle at module load (Run needs Client, Client returns Run).
from .....run.run import Run  # noqa: E402
from probe.sdk.routes import WriteOp, path_for


class IncumbentCompleted(errors.ConflictError):
    """A takeover's incumbent turned out completed (its queued close was just delivered): never resumed; the
    caller opens the attempt as its retry (`_create_run_with_policy`)."""


@dataclass(frozen=True)
class Rewind:
    """``on_conflict`` policy object (0185): resume the incumbent from a
    checkpoint, DISCARDING its step-indexed record from ``step`` onward.

    The parameterized member of the policy vocabulary — the four string
    policies need no arguments, a rewind needs its step, and carrying the step
    ON the policy means the two can never disagree. ``step`` matches W&B
    muscle memory: everything from it (inclusive) is rewritten, so a loop may
    re-log the checkpoint step itself or start one above it.

    Destructive by explicit request only, and the request is also the consent:
    a ``completed`` incumbent — the deliberate stop-then-rewind flow — reopens
    under a Rewind where a plain resume keeps refusing it. Keep-both belongs
    to :meth:`Client.fork_run`; from-scratch retries to ``"supersede"``.
    """

    step: int

    def __post_init__(self) -> None:
        if isinstance(self.step, bool) or not isinstance(self.step, int) or self.step < 0:
            raise errors.ValidationError(
                f"Rewind(step={self.step!r}): the rewind step must be a "
                "non-negative integer — the first step the relaunch will "
                "rewrite."
            )


def _repin_bracket_lease(run_id: str, write_epoch: object) -> None:
    """A reopen from THIS machine moved the run to a new epoch: carry it into
    the `probe run start` bracket's lease, if this machine holds a live one.

    The lease pins the epoch every later run-scoped CLI write stamps (0185),
    and since 1.10 that includes `probe run end`. The measured shape: `run
    start` pins 1, the quiet bracket is reaped `untracked`, the job's own
    `probe.init()` attaches and reopens (epoch 2), and `probe run end` then
    sent 1 and was refused (sync exit 1, async dead-lettered). A reopen made
    by the bracket's own job is not a newer attempt to fence out.

    Only a LIVE lease that already pins an epoch is touched: a run with no
    bracket must not grow a lease file. A reopen on ANOTHER machine cannot
    reach this file; see the PR notes. Never raises."""
    try:
        from probe.foundation.durable import run_lock

        if run_lock.lease_write_epoch(str(run_id)) is not None:
            run_lock.touch_lease(str(run_id), write_epoch=int(write_epoch))
    except Exception:  # noqa: BLE001 -- best-effort, like the lease tier itself
        pass


#: `detail.code` on a run create's 409 when a run in ANOTHER project holds the (source, external_id): it
#: names no run, so nothing resumes or rewinds a stranger's (twin: app/runs/lifecycle/create.py).
EXTERNAL_ID_IN_OTHER_PROJECT = "external_id_in_other_project"
#: Keys whose "held in another project" warning this process already showed.
_WARNED_KEYS: set[str] = set()


def is_key_in_other_project(exc: BaseException) -> bool:
    """A run create's 409 said another project's run holds the key (and named no run)."""
    detail = getattr(exc, "detail", None)
    return isinstance(exc, errors.ConflictError) and isinstance(detail, dict) and (
        detail.get("code") == EXTERNAL_ID_IN_OTHER_PROJECT)


def is_filed_in(row: dict, project_id: str | None) -> bool:
    """Whether a run sits in ``project_id``: its project (an experiment's run reads its project), or the
    experiment itself when an experiment's id was passed as the project. True when nothing was asked."""
    if project_id is None:
        return True
    return str(project_id) in {str(row.get("project_id")), str(row.get("experiment_id"))}


#: SDK reliability 2.8: the server takes per-writer leases (0271).
_LEASES_FEATURE = "run_writer_leases"
#: The attach beat's spread: this many seconds per rank of the job, capped.
_ATTACH_JITTER_PER_RANK = 0.005
_ATTACH_JITTER_MAX = 2.0


def _attach_jitter_seconds(world_size: object) -> float:
    """How long a rank may wait before its attach beat: 0 for a single process,
    ~0.3 s for 64 ranks, 2 s from 400 ranks up."""
    try:
        size = int(world_size or 0)
    except (TypeError, ValueError):
        return 0.0
    if size <= 1:
        return 0.0
    return min(_ATTACH_JITTER_MAX, _ATTACH_JITTER_PER_RANK * size)


def _writer_lease(role: str, session_id: str) -> dict:
    """Who this process is, as a lease (sent on create/attach/reopen and on
    every lease beat). Rank fields and the launch come from the launcher's environment."""
    from .....hardware.join_keys import warm_join_keys
    from .....run.closing.heartbeat import _heartbeat_interval

    warm_join_keys()  # the beat carries where this process runs: read it now, off this thread where slow

    lease: dict[str, Any] = {
        "session_id": str(session_id),
        "role": role,
        "host": socket.gethostname()[:255] or None,
        "pid": os.getpid(),
        "interactive": "ipykernel" in sys.modules,
    }
    interval = _heartbeat_interval()
    if interval > 0:
        lease["interval_seconds"] = float(interval)
    from .....settings.settings import read_launch_id

    if launch_id := read_launch_id():
        lease["launch_id"] = launch_id  # its launcher releases it when the job ends (0502)
    launched = read_process_rank(os.environ)
    if launched is not None:
        lease["rank"] = launched.rank
        if launched.size is not None and launched.size >= 1:
            lease["world_size"] = launched.size
        if launched.local_rank is not None and launched.local_rank >= 0:
            lease["local_rank"] = launched.local_rank
    return lease


def _build_writer_registration(lease: dict) -> dict:
    """``lease`` as a create or reopen registers it: with where this process runs (D9), so a pod killed before its
    first beat still names its run. A copy: the lease itself is every beat's body, which sends keys only on change."""
    from .....hardware.join_keys import get_lease_join_keys

    return {**lease, **get_lease_join_keys()}


class ReopenConflictMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def _create_run_with_policy(
        self,
        create,
        run_kw: dict,
        name: str,
        on_conflict: str | Rewind,
        *,
        experiment_id: str | None,
        project_id: str | None,
        home_project_id: str | None = None,
        max_attempts: int = 5,
    ) -> Run:
        """``create()``, except an external_id 409 is resolved by policy. ``home_project_id`` is the project
        the run opens in (an experiment's project): an incumbent outside it is never resumed, rewound or
        superseded; the run opens fresh with no key instead (`_open_without_key`).

        RESUME reopens the incumbent in place — same identity, same curve —
        which is only honest when the relaunch continues from a checkpoint;
        the step guard on the returned handle enforces that. SUPERSEDE opens a
        NEW run as ``external_id-rN`` carrying ``parent_relation="retry"``
        plus ``retry_of``/``retry_attempt`` foreign keys, for the relaunch
        that replays from step 0 (appending that into a half-dead run would
        splice two executions into one curve — the W&B ``resume="allow"``
        failure mode). Either way a dead incumbent's partial record survives:
        resume continues it, supersede tags it ``superseded``."""
        try:
            return create(run_kw, name)
        except errors.ConflictError as conflict:
            base = run_kw.get("external_id")
            if on_conflict == "error" or base is None:
                raise
            if is_key_in_other_project(conflict):
                return self._open_without_key(create, run_kw, name)
            existing_id = conflict.existing_id
            # A taken slug (`refuse`, D29) names no incumbent: if no run holds the external_id, it stands as is.
            slug_refusal = conflict if isinstance(conflict, errors.RunSlugTaken) else None
        old = None
        if existing_id:
            # The SERVER resolved the incumbent on the real key: ask it, never re-derive it from a listing.
            try:
                old = self.get_run(existing_id)
            except errors.NotFoundError:
                old = None  # raced with a delete; fall through to the scan
        if old is None:
            # Older backends send a bare 409: match BOTH halves of the key, source and external_id.
            source = (run_kw.get("source") or "api").strip().lower()
            page = self.list_runs(experiment_id=experiment_id, project_id=project_id)
            old = next(
                (
                    r
                    for r in page.items
                    if r.get("external_id") == base
                    and str(r.get("source") or "").strip().lower() == source
                ),
                None,
            )
        if old is None and slug_refusal is not None:
            raise slug_refusal
        if old is None:
            # Incumbent not on the first page: acting blind could hit the wrong run, so the 409 stands.
            raise errors.ConflictError(
                f"run {base!r} conflicts but its incumbent is not visible "
                "here — resolve the collision by hand",
            )
        if not is_filed_in(old, home_project_id):
            # An older server names the key's run in any project: a stranger's, never ours to reopen.
            return self._open_without_key(create, run_kw, name)
        status = old.get("status")
        if isinstance(on_conflict, Rewind):
            # Rewind: `completed` is ALLOWED (naming the step is the consent); a live writer still refuses.
            takeover = status in self._LIVE_RUN_STATUSES and self._supports_takeover()
            if status not in self._DEAD_RUN_STATUSES and status != RunStatus.completed and not takeover:
                raise errors.ConflictError(
                    f"run {base!r} is {status} and its writer may still be "
                    "alive — rewind refuses to hijack an open run. End it (or "
                    "let the reaper mark it crashed), then relaunch."
                )
            # Preflight BEFORE any state changes: a pre-0185 server would reopen and delete nothing, silently.
            self._require_feature(
                "run_rewind",
                "this server predates run rewind (0185): a reopen would "
                "silently ignore rewind_to_step and delete nothing. Upgrade "
                'research-os, or use on_conflict="supersede" / fork_run().',
            )
            return self._resume_run(
                old, run_kw, rewind_to_step=on_conflict.step, takeover=takeover
            )
        should_continue = on_conflict in ("auto", "resume")
        if should_continue:
            run = self._resume_incumbent(old, run_kw, base)
            if run is not None:
                return run
            # A completed run is never appended to: this attempt opens as its retry, as a deferred create of it
            # does (E7). Online and offline agree (#18); a Rewind still continues it in place.
            _diagnostics.warn(
                f"probe: run {base!r} already completed, so it is not resumed (that would append onto a good "
                f"record): this attempt continues its newest retry ({base}-rN, linked to it) if that one did not "
                "complete, else opens a new one. To continue it in place, rewind it from a checkpoint with "
                "on_conflict=probe.Rewind(step=N)."
            )
        return self._open_as_retry(
            create, run_kw, name, old, should_continue=should_continue, home_project_id=home_project_id,
            max_attempts=max_attempts,
        )

    def _resume_incumbent(self, row: dict, run_kw: dict, label: str) -> Run | None:
        """``auto``/``resume`` on one incumbent: a dead one is resumed, a live one taken over (2.3: a requeued
        job) or refused; None when it completed, which is never appended to."""
        status = row.get("status")
        try:
            if status in self._DEAD_RUN_STATUSES:
                return self._resume_run(row, run_kw)
            if status in self._LIVE_RUN_STATUSES and self._supports_takeover():
                return self._resume_run(row, run_kw, takeover=True)
        except IncumbentCompleted:
            return None  # its queued close was just delivered (`_resume_run`)
        if status == RunStatus.completed:
            return None
        raise errors.ConflictError(
            f"run {label!r} is {status} and its writer may still be alive "
            "— refusing to hijack an open run. If it is truly dead, wait "
            "for the reaper to mark it crashed, or supersede explicitly."
        )

    def _open_as_retry(
        self, create, run_kw: dict, name: str, old: dict, *, should_continue: bool, home_project_id: str | None,
        max_attempts: int,
    ) -> Run:
        """The attempt after ``old``, the key's own run. ``should_continue`` (auto/resume on a completed ``old``)
        first applies the policy to the key's newest retry: dead resumes, live takes over or refuses, completed
        takes the next slot. A retry slot a 409 names is judged the same way, so two relaunches at once never
        both open slots. Only a new slot counts toward ``max_attempts``; past it the run opens without the key,
        with a warning (labels never stop a run). DESIGN.md "Retry slots"."""
        base = run_kw["external_id"]
        newest = self._fetch_newest_retry(old, run_kw, home_project_id) if should_continue else None
        n = 2
        while True:
            if newest is not None:
                n, row = newest
                newest = None
                run = self._resume_incumbent(row, run_kw, f"{base}-r{n}")
                if run is not None:
                    return run
                n += 1
            if n > max_attempts + 1:
                run = self._open_past_ceiling(create, run_kw, name, old, max_attempts)
                self._link_retry(run, old, retry_of=old["id"])
                return run
            retry_id = f"{base}-r{n}"
            retry_kw = dict(
                run_kw,
                external_id=retry_id,
                parent_run_id=old["id"],
                parent_relation="retry",
                # The SDK derived this parent (an id collision), nobody
                # declared it: stored as observed, not as a person's claim.
                parent_provenance="observed_call",
            )
            if name == base and retry_kw.get("authored_by") is None and not retry_kw.get("description"):
                # `retry_id` is SDK-composed (`<base>-r2`): it declares itself unless the caller did, or a
                # description (someone's words) rides along (DESIGN.md).
                retry_kw["authored_by"] = agent_session.AUTHORSHIP_COMPOSED
            try:
                run = create(retry_kw, retry_id if name == base else name)
                break
            except errors.RunSlugTaken:
                raise  # the caller's own slug: every slot would take it, so no slot is free for it
            except errors.ConflictError as conflict:
                taken = self._get_slot_incumbent(conflict, old, home_project_id) if should_continue else None
                if taken is not None:
                    newest = (n, taken)  # a retry the listing missed, or one a concurrent relaunch just opened
                else:
                    n += 1
        # link() is the sanctioned foreign-keys surface (create_run does not
        # take them); per-key new-wins, so this cannot clobber anything.
        self._link_retry(run, old, retry_of=old["id"], retry_attempt=n)
        return run

    def _link_retry(self, run: Run, old: dict, **foreign_keys) -> None:
        """Record ``run`` as a retry of ``old`` (``retry_of``, plus ``retry_attempt`` for a slot), and tag a
        dead ``old`` superseded: it is a crashed attempt a newer one replaced."""
        run.link(**foreign_keys)
        if old.get("status") in self._DEAD_RUN_STATUSES:
            tags = sorted({*(old.get("tags") or []), "superseded"})
            # sync=True: `tags` REPLACEs a just-read list, and a queued op would sit outside the new run's
            # finish barrier (it carries the OLD run's run_ref). DESIGN.md.
            self.send("PATCH", path_for(WriteOp.RUN_PATCH, old['id']), {"tags": tags})

    def _fetch_newest_retry(self, old: dict, run_kw: dict, home_project_id: str | None) -> tuple[int, dict] | None:
        """The key's newest retry, ``(N, row)`` of ``<key>-rN`` linked ``retry_of`` ``old``, or None. A failed
        listing reads as none: the slot walk then reads each taken slot from its 409, from r2 up."""
        base = str(run_kw["external_id"])
        source = (run_kw.get("source") or "api").strip().lower()
        try:
            page = self.list_runs(foreign_key=f"retry_of:{old['id']}", limit=200)
        except errors.RosError:
            return None
        newest: tuple[int, dict] | None = None
        for row in page.items:
            suffix = str(row.get("external_id") or "").removeprefix(f"{base}-r")
            if (suffix == str(row.get("external_id")) or not suffix.isdigit() or not is_filed_in(row, home_project_id)
                    or str(row.get("source") or "").strip().lower() != source):
                continue
            if newest is None or int(suffix) > newest[0]:
                newest = (int(suffix), row)
        return newest

    def _get_slot_incumbent(
        self, conflict: errors.ConflictError, old: dict, home_project_id: str | None
    ) -> dict | None:
        """The run a retry slot's 409 names, when it is a retry of ``old`` and so ours to judge; None moves on
        to the next slot. A run that only shares the retry-shaped key (a user's own ``eval-r2``) is never
        judged: reopening it would append this attempt onto a stranger's record. ``parent_run_id`` rides in
        the slot's create body, so a retry whose ``link()`` never landed still matches."""
        if not conflict.existing_id or is_key_in_other_project(conflict):
            return None
        try:
            row = self.get_run(conflict.existing_id)
        except errors.NotFoundError:
            return None
        if row.get("parent_run_id") != old["id"] or row.get("parent_relation") != "retry":
            return None
        return row if is_filed_in(row, home_project_id) else None

    @staticmethod
    def _open_past_ceiling(create, run_kw: dict, name: str, old: dict, max_attempts: int) -> Run:
        """Every retry slot is taken: the run still opens, keyless and linked to ``old`` as a retry, with a
        warning (a key only labels the run; it never stops one)."""
        base = run_kw["external_id"]
        _diagnostics.warn(
            f"probe: {base!r} already has {max_attempts} retries ({base}-r2 to {base}-r{max_attempts + 1}), "
            f"worth a look: this run opens without the key, linked to {base!r} as a retry, and cannot be resumed "
            "by key."
        )
        fresh_kw = {key: value for key, value in run_kw.items() if key != "external_id"}
        fresh_kw.update(parent_run_id=old["id"], parent_relation="retry", parent_provenance="observed_call")
        return create(fresh_kw, name)

    @staticmethod
    def _open_without_key(create, run_kw: dict, name: str) -> Run:
        """The key's run is in another project: this run opens fresh, keyless, so no relaunch can find it."""
        base = str(run_kw.get("external_id"))
        if base not in _WARNED_KEYS:
            _WARNED_KEYS.add(base)
            _diagnostics.warn(
                f"probe: a run with this key ({base}) exists in another project; this run starts fresh and "
                "cannot be resumed by key."
            )
        return create({key: value for key, value in run_kw.items() if key != "external_id"}, name)

    @staticmethod
    def _attached_owns_verdict(row: dict) -> bool:
        """Whether a job attaching to ``row`` from inside the work owns the
        run's verdict: no finalizing `probe exec` launcher names this run, and
        this process is not a non-zero rank of a distributed job."""
        from .....fluent.attach import _nonzero_global_rank
        from .....run.launch.execute import EXEC_FINALIZES_ENV

        finalized = (os.environ.get(EXEC_FINALIZES_ENV) or "").strip() == str(row.get("id"))
        return not finalized and _nonzero_global_rank() is None

    def _leases_available(self) -> bool:
        """Whether this client's server takes per-writer leases (2.8). A failed
        preflight reads as "no": the run-level heartbeat, as before."""
        try:
            return self.supports_feature(_LEASES_FEATURE)
        except Exception:  # noqa: BLE001 -- never a reason for a run not to open
            return False

    def _lease_for_create(
        self, body: dict, *, heartbeat: bool, awaiting_attach: bool, launcher: bool
    ) -> tuple[str | None, dict | None]:
        """Ask for a `leases` run when this process will beat for it: adds
        `liveness_protocol` + `writer` to the create body. Returns the session
        and lease the handle must carry, or (None, None).

        A HAND-OFF (`awaiting_attach`: `probe exec -- sbatch`,
        `--detached-launcher`) asks for `leases` too, with NO writer: the job's
        ranks each register their own lease when they attach (`attach_run`),
        and the run closes by the lease rules like any other (plan 2.8: every
        rank holds a lease). Without it the run stayed legacy, where the ranks'
        writer-gone reports change nothing and a scancel'd job waited for the
        900 s reaper. The submitter holds no lease on purpose: it exits the
        moment the scheduler accepts the job, so its release would end the run
        as `completed` before the work starts (a launcher's release waives the
        rank slots), and a lease it never released would expire into a false
        `writer_lost` on every job queued or running past an hour. The
        created-sweep still ends a hand-off nobody attaches to. A hand-off
        whose opener beats the run itself (`heartbeat=True`) stays legacy: its
        run-level heartbeat would flip the run anyway."""
        if awaiting_attach:
            if not heartbeat and self._leases_available():
                body["liveness_protocol"] = "leases"
            return None, None
        if not heartbeat or not self._leases_available():
            return None, None
        session_id = str(uuid.uuid4())
        lease = _writer_lease("launcher" if launcher else "owner", session_id)
        body["liveness_protocol"] = "leases"
        body["writer"] = _build_writer_registration(lease)
        return session_id, lease

    def _supports_takeover(self) -> bool:
        """Whether the server takes over a silent `running` run (2.3). A
        failed preflight reads as "no": today's ConflictError, not a new
        failure mode at init."""
        try:
            return self.supports_feature("run_reopen_takeover")
        except errors.RosError:
            return False

    def _supports_reopen_precondition(self) -> bool:
        """Whether a reopen may carry `expected_write_epoch` without keep_epoch (D20): an older server 422s it, so
        a failed preflight reads as "no" and the reopen goes without the precondition, as before."""
        try:
            return self.supports_feature("run_reopen_expected_epoch")
        except errors.RosError:
            return False
