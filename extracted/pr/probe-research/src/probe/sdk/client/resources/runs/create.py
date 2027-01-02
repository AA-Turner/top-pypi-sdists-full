"""RunCreateMixin, Client's methods: create a run: its body, idempotent create, experiment and
project-direct runs (twin: app/runs)."""

from __future__ import annotations
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any
from ....values import values as _coerce
from ....values.values import to_metadata
from ....values.times import to_iso_time
from ....values.run_type import to_run_type
from ....values.total_steps import to_total_steps
from probe.generated.enums import OnSlugTaken

from .... import agent_session, errors
from ....delivery.transport.failures import outcome_unknown
from ....keep_secrets import use_run_reason
from ....delivery.transport.deadlines import wait_out_retry_after


# Late import to avoid a cycle at module load (Run needs Client, Client returns Run).
from ....run.run import Run  # noqa: E402


class RunCreateMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- runs (create) ------------------------------------------------------
    @staticmethod
    def _run_create_body(
        name: str | None,
        *,
        description: str | None,
        notes: str | None,
        source: str,
        external_id: str | None,
        parent_run_id: str | None,
        parent_relation: str | None,
        group_id: str | None,
        config: dict | None,
        tags: list[str] | None,
        metadata: dict | None,
        labeled_point_budget: int | None,
        slug: str | None = None,
        on_slug_taken: str = OnSlugTaken.next_free,
        heartbeat: bool = True,
        awaiting_attach: bool = False,
        launcher: bool = False,
        authored_by: str | None = None,
        parent_provenance: str | None = None,
        started_at: str | datetime | None = None,
        run_type: str | None = None,
        total_steps: int | None = None,
        hidden: bool | None = None,
        email_alerts: bool | None = None,
        stage: str | None = None,
    ) -> dict[str, Any]:
        # 0268 (plan 2.5): a fresh key per create, so the SAME body can be sent
        # again when its response is lost and the server hands back the run it
        # already made instead of a second one. Sent always: a server that
        # predates the field ignores it, and the re-send is gated on the
        # feature (`_create_idempotently`), never on the key being present.
        body: dict[str, Any] = {"source": source, "creation_key": uuid.uuid4().hex}
        # Stamped even when `name` is omitted: `authored_by` also governs
        # `description_customized`, and a run created with a description and no
        # name still has an authored field on it. A caller's name is the run's
        # identifier and goes undeclared, so the server keeps it, and any
        # description sent beside it (agent_session.default_authorship). A name
        # Probe composed declares `composed`, unless a description rides along:
        # those are someone's words, and `composed` would mark them a placeholder.
        if authored_by is None and isinstance(name, agent_session.ComposedName) and not description:
            authored_by = agent_session.AUTHORSHIP_COMPOSED
        _put_authorship(body, authored_by, is_new_run_name=bool(name))
        # OMITTED, not null: `name` is optional server-side since 0080, and leaving
        # it out is the only way to say "the server picks it". `min_length=1` on
        # the server field also means an explicit null and an empty string are not
        # interchangeable here.
        if name is not None:
            body["name"] = name
        # The run's own slug (server 0.110.0.0), stored in the `slug` column.
        # Omitted = the server mints a petname, which stays the normal case. A
        # TAKEN one follows `on_slug_taken` (D29): the SDK takes the next free
        # `<slug>-N` (a slug never stops a run); the CLI sends `refuse` to ask.
        if slug is not None:
            body["slug"] = slug
            body["on_slug_taken"] = _to_slug_policy(on_slug_taken)
        if description is not None:
            body["description"] = description
        # Separate from `description` on purpose (server 0096): a description says
        # what the run IS, notes is the caveat a later reader needs ("suspect, the
        # dataloader was stale"). With one field the two compete.
        if notes is not None:
            body["notes"] = notes
        if external_id is not None:
            body["external_id"] = external_id
        if parent_run_id is not None:
            # NO DEFAULT. This read `parent_relation or "fork"` and quietly stamped
            # `fork` on every parent whose relation the caller left unset -- turning
            # the server's 422 (`RunCreate._parent_pair`, mirrored by
            # `runs_parent_pair_chk`) into a silent success carrying a word nobody
            # chose. The miles integration hit it exactly: its own comment says none
            # of the four honestly describes "evaluated this run's checkpoint", so it
            # deliberately omitted the relation, and this line supplied `fork` anyway.
            if not parent_relation:
                raise errors.BadArgument(
                    argument="parent_run_id", message="parent_run_id needs parent_relation — fork, resume, retry or "
                    "branch. They mean different things and a guess is stored as a "
                    "claim. If this run CONSUMED the parent's output rather than "
                    "re-attempting it (an eval of its checkpoint, training on its "
                    "rollouts), that is a lineage relation, not parentage: use "
                    "`probe lineage add --relation consumes`."
                )
            body["parent_run_id"] = parent_run_id
            body["parent_relation"] = parent_relation
            if parent_provenance is not None:
                # How the parent is known (server 0255): `observed_call` when
                # the SDK derived it itself; omitted means the caller declared it.
                body["parent_provenance"] = parent_provenance
        if group_id is not None:
            body["group_id"] = group_id
        if config is not None:
            # Plan (c): a Namespace, dataclass, DictConfig or numpy leaf used to
            # reach the server as one repr() string (or a 422). Every create
            # path funnels through here; a dict that is already plain comes
            # back equal.
            body["config"] = _coerce.to_config(config)
        if tags is not None:
            body["tags"] = tags
        if metadata is not None:
            body["metadata"] = to_metadata(metadata)
        # Per-run labeled-point budget (server 0061): a run that will log more
        # per-sample points than the server default declares its plan up front.
        if labeled_point_budget is not None:
            body["labeled_point_budget"] = labeled_point_budget
        # 0205. The server DERIVES liveness_mode from signals rather than taking
        # a label, and this is the signal: "this process will beat for the run"
        # gets last_heartbeat_at stamped at insert, so an owned run is never
        # momentarily indistinguishable from an unowned one. Sent only when
        # true, so a pre-0205 server sees the request it always saw.
        if heartbeat:
            body["heartbeat"] = True
        if launcher:
            # A fact about the CALLER, not a mode: "I am wrapping a child".
            body["launcher"] = True
        if awaiting_attach:
            # A hand-off: the row is for a job that has not started. Nothing owns
            # it yet, so it lands 'created' and the sweep is the backstop.
            body["awaiting_attach"] = True
        if run_type is not None:
            # Omitted = undeclared: the server reads it as `general`, and an RL writer may still mark it `rl`.
            body["run_type"] = to_run_type(run_type)
        if total_steps is not None:
            # Omitted = unknown: a trainer integration may still fill it with its own count (0515).
            body["total_steps"] = to_total_steps(total_steps)
        # 0586: the run's flags, omitted = the server's defaults (shown, emails on). Only the creator sends them; a
        # resume or an attach never re-sends them, so a person's later change is kept.
        if hidden is not None:
            body["hidden"] = bool(hidden)
        if email_alerts is not None:
            body["email_alerts"] = bool(email_alerts)
        if started_at is not None:
            # A re-logged past run keeps its real start (0269; the server needs the
            # creation_key above and stores a future time as its own now).
            body["started_at"] = to_iso_time(started_at, label="started_at")
        if stage is not None:
            # The plan stage this run serves; an unknown key still creates the run (`stage_applied: false`).
            body["stage"] = stage
        return body

    def _ask_spill_url(self, body: dict[str, Any]) -> None:
        """T9.24: an outbox on a throwaway disk asks the run-open answer for a spill URL (`run/closing/pod_spill`).
        An older server ignores the field."""
        try:
            from ....run.launch import ephemeral

            if not ephemeral.describe(str(self.journal.dir)).get("durable", True):
                body["is_outbox_throwaway"] = True
        except Exception:  # noqa: BLE001 -- unknown disk: no spill, as before
            pass

    def create_run(
        self,
        experiment_id: str,
        name: str | None,
        *,
        description: str | None = None,
        notes: str | None = None,
        source: str = "api",
        external_id: str | None = None,
        parent_run_id: str | None = None,
        parent_relation: str | None = None,
        parent_provenance: str | None = None,
        group_id: str | None = None,
        config: dict | None = None,
        tags: list[str] | None = None,
        metadata: dict | None = None,
        heartbeat: bool = True,
        awaiting_attach: bool = False,
        launcher: bool = False,
        labeled_point_budget: int | None = None,
        slug: str | None = None,
        on_slug_taken: str = OnSlugTaken.next_free,
        authored_by: str | None = None,
        project_id: str | None = None,
        started_at: str | datetime | None = None,
        run_type: str | None = None,
        total_steps: int | None = None,
        hidden: bool | None = None,
        email_alerts: bool | None = None,
        stage: str | None = None,
    ) -> Run:
        """Create an experiment-attached run
        (``POST /v1/projects/{P}/experiments/{E}/runs``; ``project_id`` saves the
        lookup of where the experiment is filed).

        0220: a run carries no authored document. Projects and experiments
        keep theirs as ``document``, which is the Overview page's marked block.
        """
        body = self._run_create_body(
            name,
            slug=slug,
            on_slug_taken=on_slug_taken,
            description=description,
            notes=notes,
            source=source,
            external_id=external_id,
            parent_run_id=parent_run_id,
            parent_relation=parent_relation,
            parent_provenance=parent_provenance,
            group_id=group_id,
            config=config,
            tags=tags,
            metadata=metadata,
            labeled_point_budget=labeled_point_budget,
            heartbeat=heartbeat,
            awaiting_attach=awaiting_attach,
            launcher=launcher,
            authored_by=authored_by,
            started_at=started_at,
            run_type=run_type,
            total_steps=total_steps,
            hidden=hidden,
            email_alerts=email_alerts,
            # Sent only to a server with plan stages; never fails the create (`PlansMixin`).
            stage=self._get_stage_to_send(stage),
        )
        session_id, lease = self._lease_for_create(
            body, heartbeat=heartbeat, awaiting_attach=awaiting_attach, launcher=launcher
        )
        self._ask_spill_url(body)
        def create_in(project: str, experiment: str) -> Any:
            try:
                return self._create_idempotently(
                    # Literal call site: the tests/test_parity.py AST scan must see the route.
                    lambda replay: self.transport.post(
                        f"/v1/projects/{project}/experiments/{experiment}/runs",
                        body,
                        idempotent=replay,
                    ),
                    path=f"/v1/projects/{project}/experiments/{experiment}/runs",
                    body=body,
                )
            except errors.ConflictError as conflict:
                self._raise_if_slug_taken(conflict, body)
                raise

        # A 404 creates nothing, so a remembered home gone stale is re-asked
        # and the create sent once more (`_on_experiment`).
        data = self._on_experiment(create_in, experiment_id, project_id)
        self._verify_slug_written(slug, data, on_slug_taken)
        self._warn_if_notes_dropped(notes, data, "runs")
        warn_if_stage_not_applied(body.get("stage"), data)
        return self._opened(
            self._wrap_run(
                data,
                heartbeat=heartbeat,
                session_id=session_id,
                lease=lease,
                # The create's own transaction wrote it.
                lease_registered=lease is not None,
                # The create carried the lease: the run is on leases.
                lease_protocol="leases" if lease is not None else None,
            )
        )

    def _create_idempotently(
        self, send: Callable[[bool], Any], *, path: str | None = None, body: dict | None = None
    ) -> Any:
        """Send a run create once, and AGAIN only when that is provably safe.

        ``send(replay)`` posts the create body, which carries its own
        ``creation_key``; ``replay=True`` lets the transport retry it like a
        read. A create whose outcome is unknown (read timeout, dropped
        connection, 502/503/504 -- ``outcome_unknown``) may have committed, so
        re-sending it is safe only on a server that replays a key it has seen
        (``run_creation_key``). There it comes back with the run it already
        made; anywhere else the failure stands, because a second POST would be
        a second run (or, with an ``external_id``, a 409 against itself).

        The feature is read only on that failure, so a healthy create costs no
        extra request; once the answer is cached, the first send already
        retries.

        A 429 on the first send is re-sent on ANY server: rate limiting refuses
        a request before processing it, so nothing can have landed. Every
        re-send first waits the failure's ``Retry-After`` by the transport's
        own rule for that header: inside init's budget, whenever the budget
        still holds it; outside one, up to the inline cap. When it does not
        fit, the failure is raised at once instead (`wait_out_retry_after`).

        Every create leaves ``_last_run_create`` behind for
        ``PROBE_INIT_FALLBACK=offline`` (plan 2.12): the request as sent, and
        whether it LANDED (``landed``: this client got the run back) or was REFUSED (``refused``: a 4xx, such as
        the 409 a resume or rewind then acts on, so a later failure never defers it). One that
        did not land is what the fallback records -- the offline queue keeps it
        and replays it verbatim at sync ONLY if the server says its key already
        made a run (`offline.deliver_create`), so whether a lost answer "may have
        landed" is decided by the server, never guessed here. One that landed
        stops the fallback: recording offline would make a second run."""
        record = {"path": path, "body": body, "landed": False} if path and body else None
        self._last_run_create = record

        def attempt(replay: bool) -> Any:
            try:
                with use_run_reason(None, surface=self.transport.surface):  # a direct `create_run` in a job
                    created = send(replay)
            except errors.RosError as exc:
                status = exc.status
                if record is not None and status is not None and 400 <= status < 500 and status not in (408, 429):
                    record["refused"] = True  # Probe answered (a 409 a resume then acts on): never deferred
                raise
            if record is not None:
                record["landed"] = True
            return created

        known = getattr(self, "_server_features_cache", None)
        replay_known = known is not None and self._CREATION_REPLAY_FEATURE in known
        try:
            return attempt(replay_known)
        except errors.RosError as exc:
            if replay_known:
                raise  # the transport already retried it within its own policy
            rate_limited = exc.status == 429
            if not rate_limited and not outcome_unknown(exc):
                raise
            try:
                supported = self.supports_feature(self._CREATION_REPLAY_FEATURE)
            except errors.RosError:
                supported = False  # cannot tell: only a 429 is still safe to re-send
            if not (supported or rate_limited):
                raise
            if not wait_out_retry_after(exc, minimum=0.5 if rate_limited else 0.0):
                raise
            replay = supported
        return attempt(replay)

    @staticmethod
    def _raise_if_slug_taken(conflict: errors.ConflictError, body: dict) -> None:
        """Raise ``conflict`` as `RunSlugTaken` when it refused this create's slug: sent under `refuse`, and the
        409 names a free `suggestion` and no incumbent (an external_id 409 names one in `existing_id`)."""
        if (
            body.get("slug") is not None
            and body.get("on_slug_taken") == OnSlugTaken.refuse.value
            and conflict.suggestion
            and not conflict.existing_id
        ):
            raise errors.RunSlugTaken.from_conflict(conflict) from conflict

    @staticmethod
    def _verify_slug_written(slug: str | None, row: dict, on_slug_taken: str) -> None:
        """Say so when the run's stored slug is not the one asked for. Under `next_free` it was taken
        (`<slug>-N`), cleaned, or dropped by a backend predating run slugs: one warning, never a raise, as a
        slug never stops a run (D24). Under `refuse` the server stores it verbatim or answers 409, so a
        different one means a backend that ignored the field: the caller (the CLI) must not exit 0 holding
        a handle it does not own."""
        if slug is None:
            return
        written = row.get("slug")
        if written == slug:
            return
        if OnSlugTaken(on_slug_taken) == OnSlugTaken.refuse:
            raise errors.CapabilityUnavailable(
                "run slugs",
                f"this backend ignored the run slug {slug!r} (it stored "
                f"{written!r}); run slugs need research-os >= 0.110.0.0"
            )
        from .....foundation.safe_warn import safe_warn  # never raises, even under `-W error`

        safe_warn.warn(
            f"probe: this run's slug is {written!r}, not {slug!r}: that one was taken, or not usable as written. "
            "Next time pick a slug that says what is different about this run.",
            stacklevel=4,
        )

    def create_project_run(
        self,
        project_id: str,
        name: str | None,
        *,
        description: str | None = None,
        notes: str | None = None,
        source: str = "api",
        external_id: str | None = None,
        parent_run_id: str | None = None,
        parent_relation: str | None = None,
        parent_provenance: str | None = None,
        config: dict | None = None,
        tags: list[str] | None = None,
        metadata: dict | None = None,
        heartbeat: bool = True,
        awaiting_attach: bool = False,
        launcher: bool = False,
        labeled_point_budget: int | None = None,
        slug: str | None = None,
        on_slug_taken: str = OnSlugTaken.next_free,
        authored_by: str | None = None,
        started_at: str | datetime | None = None,
        run_type: str | None = None,
        total_steps: int | None = None,
        hidden: bool | None = None,
        email_alerts: bool | None = None,
        stage: str | None = None,
    ) -> Run:
        """POST /v1/projects/{id}/runs — open a PROJECT-DIRECT run (W&B shape).

        The experiment level is optional grouping; a run opened here attaches
        straight to the project. No ``group_id``: run groups are
        experiment-anchored, so the backend rejects one on a direct run (422).

        0220: a run carries no authored document. Projects and experiments
        keep theirs as ``document``, which is the Overview page's marked block.
        """
        body = self._run_create_body(
            name,
            slug=slug,
            on_slug_taken=on_slug_taken,
            description=description,
            notes=notes,
            source=source,
            external_id=external_id,
            parent_run_id=parent_run_id,
            parent_relation=parent_relation,
            parent_provenance=parent_provenance,
            group_id=None,
            config=config,
            tags=tags,
            metadata=metadata,
            labeled_point_budget=labeled_point_budget,
            heartbeat=heartbeat,
            awaiting_attach=awaiting_attach,
            launcher=launcher,
            authored_by=authored_by,
            started_at=started_at,
            run_type=run_type,
            total_steps=total_steps,
            hidden=hidden,
            email_alerts=email_alerts,
            # Sent only to a server with plan stages; never fails the create (`PlansMixin`).
            stage=self._get_stage_to_send(stage),
        )
        session_id, lease = self._lease_for_create(
            body, heartbeat=heartbeat, awaiting_attach=awaiting_attach, launcher=launcher
        )
        self._ask_spill_url(body)
        try:
            data = self._create_idempotently(
                # Literal call site: the tests/test_parity.py AST scan must see the route.
                lambda replay: self.transport.post(
                    f"/v1/projects/{project_id}/runs", body, idempotent=replay
                ),
                path=f"/v1/projects/{project_id}/runs",
                body=body,
            )
        except errors.ConflictError as conflict:
            self._raise_if_slug_taken(conflict, body)
            raise
        except errors.NotFoundError as exc:
            # A pre-0054 backend has no such route, and its route-level 404
            # ("Not Found") is indistinguishable from a missing project. The
            # handler's own 404 says "project not found"; anything else means
            # the backend predates the route — say so, and say what to do
            # (the browse/search degraded-backend standard).
            if "project" not in str(exc).lower():
                raise errors.NotFoundError(
                    "this research-os backend predates POST /v1/projects/{id}/runs "
                    "(project-direct runs, 0054). Upgrade the backend, or open "
                    "the run inside an experiment (--experiment / run(experiment=...)).",
                    status=exc.status,
                    detail=exc.detail,
                ) from exc
            raise _as_missing_project(exc) from exc
        self._verify_slug_written(slug, data, on_slug_taken)
        self._warn_if_notes_dropped(notes, data, "runs")
        warn_if_stage_not_applied(body.get("stage"), data)
        return self._opened(
            self._wrap_run(
                data,
                heartbeat=heartbeat,
                session_id=session_id,
                lease=lease,
                # The create's own transaction wrote it.
                lease_registered=lease is not None,
                # The create carried the lease: the run is on leases.
                lease_protocol="leases" if lease is not None else None,
            )
        )
from probe.sdk.values.stage_key import warn_if_stage_not_applied  # noqa: E402 -- pieces need each other
from probe.sdk.client.authorship import _put_authorship  # noqa: E402 -- pieces need each other; the front door loads this one first


def _to_slug_policy(value: str) -> str:
    try:
        return OnSlugTaken(value).value
    except ValueError:
        choices = ", ".join(member.value for member in OnSlugTaken)
        raise errors.BadArgument(f"{value!r} is not one of: {choices}", argument="on_slug_taken") from None


def _as_missing_project(exc: errors.NotFoundError) -> errors.ProjectNotFound:
    """The project-direct create's own 404 (its project is gone), as the kind `probe.init()` stops on."""
    missing = errors.ProjectNotFound(str(exc), status=exc.status, detail=exc.detail)
    for name in ("server_message", "reason", "route", "workspace_limit_applied", "idempotency_key"):
        setattr(missing, name, getattr(exc, name, None))
    return missing
