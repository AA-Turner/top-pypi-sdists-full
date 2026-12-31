"""PlansMixin, Client's methods: a project's plan stages -- save the plan, read it, list every plan, link a run
or experiment to a stage, add a stage update -- and the stage a run or experiment create carries (twin:
app/projects/plans)."""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import quote

from probe.foundation.compat.compat import StrEnum
from probe.generated.api_paths import (
    PLANS,
    PROJECT_PLAN,
    PROJECT_PLAN_LINKS,
    PROJECT_PLAN_STAGE_RECORDS,
    PROJECT_PLAN_STAGE_UPDATES,
)

from .... import errors
from ....errors import CapabilityUnavailable
from ....delivery.transport.deadlines import deadline_scope, without_patience
from ....values.stage_key import (
    PLAN_STAGES_FEATURE,
    STAGE_KEY_RULE,
    StageStatus,
    is_stage_key,
    warn_stage_once,
)

#: Seconds a create waits to learn whether the server takes `stage`, within the create's own deadline: a stalled
#: lookup leaves the create its time.
STAGE_LOOKUP_SECONDS = 2.0
#: The server's 409 codes on a plan save.
PLAN_REVISION_CONFLICT = "plan_revision_conflict"
PLAN_SOURCE_CONFLICT = "plan_source_conflict"


class PlanListUnavailable(CapabilityUnavailable):
    """The server predates `GET /v1/plans`; one project's plan still reads (`get_plan`)."""

    def __init__(self) -> None:
        super().__init__("plan list", "this server has no plan list yet")


class LinkRole(StrEnum):
    """How a record joins a stage: its one assignment, or cited as evidence."""

    ASSIGNED = "assigned"
    EVIDENCE = "evidence"


def get_error_code(exc: BaseException) -> str | None:
    """The server's `code` on an error answer, in either shape it sends it."""
    if not isinstance(exc, errors.RosError):
        return None
    code = getattr(getattr(exc, "server_message", None), "code", None)
    if code:
        return str(code)
    detail = exc.detail
    if isinstance(detail, Mapping) and detail.get("code"):
        return str(detail["code"])
    return None


class PlansMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client.

    Sent straight, never queued: a plan save must carry the file as it is when sent, and a refusal
    (409 on a stale revision, 422 on an unknown stage) is the answer the caller acts on."""

    def get_plan(self, project_id: str) -> dict[str, Any]:
        """``GET /v1/projects/{ref}/plan``: ``{plan, stages}``; ``{plan: None, stages: []}`` before any save."""
        return self.transport.get(PROJECT_PLAN.format(project_ref=_quote(project_id))) or {
            "plan": None,
            "stages": [],
        }

    def list_plans(
        self,
        *,
        project: str | None = None,
        state: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
    ) -> dict[str, Any]:
        """``GET /v1/plans``: ``{plans, next_cursor}``, one page of every plan you can read, last saved first.
        `project` (id or slug) and `state` (``draft`` or ``approved``) narrow it; a `cursor` only continues the
        same filters. `PlanListUnavailable` on a server without the route."""
        filters = {
            "project": str(project).strip().removeprefix("id:") if project is not None else None,
            "state": state,
            "limit": limit,
            "cursor": cursor,
        }
        sent = {name: value for name, value in filters.items() if value is not None}
        try:
            answer = self.transport.get(PLANS, params=sent or None)
        except errors.NotFoundError as exc:
            if errors.is_route_absent(exc):
                raise PlanListUnavailable() from None
            raise
        return answer or {"plans": [], "next_cursor": None}

    def list_plan_stage_records(
        self, project_id: str, stage: str, *, cursor: str | None = None
    ) -> dict[str, Any]:
        """``GET /v1/projects/{ref}/plan/stages/{key}/records``: ``{records, next_cursor}``, one page of a stage's
        records, oldest first. Start from the stage's ``records_cursor``."""
        return self.transport.get(
            PROJECT_PLAN_STAGE_RECORDS.format(project_ref=_quote(project_id), stage_key=_quote(stage)),
            params={"cursor": cursor} if cursor else None,
        ) or {"records": [], "next_cursor": None}

    def save_plan(self, project_id: str, body: Mapping[str, Any], *, can_queue: bool = False) -> dict[str, Any] | None:
        """``PUT /v1/projects/{ref}/plan`` with the whole plan and its ``base_revision``: the saved plan.
        ``can_queue``: a send Probe did not answer is queued (`Client.write`) and None returned; sent later, an
        older base than the plan's then is refused (409), never written over it (outbox T9.13)."""
        if can_queue:
            return self.write("PUT", PROJECT_PLAN.format(project_ref=_quote(project_id)), dict(body))
        return self.transport.put(PROJECT_PLAN.format(project_ref=_quote(project_id)), dict(body))

    def set_plan_link(
        self,
        project_id: str,
        record: str,
        *,
        role: LinkRole | str,
        stage: str | None,
        should_remove: bool = False,
        can_queue: bool = False,
    ) -> dict[str, Any] | None:
        """``PUT /v1/projects/{ref}/plan/links``. `record` is ``run:<id>`` or ``experiment:<id>``. `assigned`
        replaces the record's stage (None clears it); `evidence` cites it on `stage`, or with
        `should_remove` drops the citation. ``can_queue``: as :meth:`save_plan`'s."""
        body: dict[str, Any] = {"record": record, "role": LinkRole(role).value, "stage": stage}
        if should_remove:
            body["remove"] = True
        if can_queue:
            answer = self.write("PUT", PROJECT_PLAN_LINKS.format(project_ref=_quote(project_id)), body)
            if answer is None:
                return None
        else:
            answer = self.transport.put(PROJECT_PLAN_LINKS.format(project_ref=_quote(project_id)), body) or {}
        return {} if _is_elided(answer) else answer

    def add_plan_update(
        self,
        project_id: str,
        stage: str,
        *,
        note: str,
        update_key: str,
        status: StageStatus | str | None = None,
        evidence: Sequence[str] = (),
        criterion: str | None = None,
        can_queue: bool = False,
    ) -> dict[str, Any] | None:
        """``POST /v1/projects/{ref}/plan/stages/{key}/updates``: progress, a blocker, or `complete` (which
        needs a note saying how the stage's `Done when` was met). The same `update_key` again is a replay.
        `criterion`, with complete: the `Done when` checked; a 409 `plan_criterion_changed` when the stage's
        differs now. The answer's `confirmed_criterion` is the one it confirmed. ``can_queue``: as
        :meth:`save_plan`'s."""
        body: dict[str, Any] = {"note": note, "evidence": list(evidence), "update_key": update_key}
        if status is not None:
            body["status"] = StageStatus(status).value
        if criterion is not None:
            body["criterion"] = criterion
        if can_queue:
            answer = self.write("POST", PROJECT_PLAN_STAGE_UPDATES.format(project_ref=_quote(project_id), stage_key=_quote(stage)), body)
            if answer is None:
                return None
        else:
            answer = (
                self.transport.post(
                    PROJECT_PLAN_STAGE_UPDATES.format(project_ref=_quote(project_id), stage_key=_quote(stage)), body
                )
                or {}
            )
        if not _is_elided(answer):
            return answer
        stages = self.get_plan(project_id).get("stages") or []
        return next((row.get("last_update") or {} for row in stages if row.get("key") == stage), {})

    def _get_stage_to_send(self, stage: str | None, *, can_be_unknown: bool = False) -> str | None:
        """The `stage` a run or experiment create may carry: None (one warning) when it is not a key, the
        server predates plan stages, or the feature lookup itself failed. Never fails the create.
        ``can_be_unknown``: a create that may queue keeps it when the lookup failed; Probe checks it when it is
        sent, and a refusal keeps the write with its text (outbox T9.13)."""
        if stage is None:
            return None
        if not is_stage_key(stage):
            warn_stage_once(
                f"bad:{stage}",
                f"probe: {stage!r} is not a stage key ({STAGE_KEY_RULE}); "
                "created without a stage. `probe plan show` lists the keys.",
            )
            return None
        if getattr(self, "_has_stage_lookup_failed", False):
            is_supported = None
        else:
            try:
                with without_patience(), deadline_scope(time.monotonic() + STAGE_LOOKUP_SECONDS):
                    is_supported = self.supports_feature(PLAN_STAGES_FEATURE)
            except Exception:  # noqa: BLE001 -- network, 5xx or out of time: unknown is unsupported, for the stage
                self._has_stage_lookup_failed = (
                    True  # asked once per client: the next create does not wait again
                )
                is_supported = None
        if is_supported is None and can_be_unknown:
            return stage
        if is_supported is None:
            warn_stage_once(
                "lookup",
                f"probe: could not ask the server about plan stages; created without "
                f"stage {stage!r}. Set it later: probe run set <run> --stage {stage}",
            )
            return None
        if not is_supported:
            warn_stage_once(
                "old",
                f"probe: this Probe server has no plan stages yet; created without "
                f"stage {stage!r}.",
            )
            return None
        return stage


def _is_elided(answer: object) -> bool:
    """A daemon retry's replay of a link or update answer too large to store: `{idempotent_replay, body_elided}`."""
    return isinstance(answer, Mapping) and answer.get("body_elided") is True


def _quote(segment: str) -> str:
    """One path segment; an empty one would reach another route."""
    if not str(segment).strip():
        raise errors.ValidationError("name the project or stage: it can't be empty")
    return quote(str(segment).strip().removeprefix("id:"), safe="")
