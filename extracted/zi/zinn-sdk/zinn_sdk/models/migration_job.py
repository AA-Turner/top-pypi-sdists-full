from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_job_status import MigrationJobStatus
from ..models.migration_mode import MigrationMode
from ..models.migration_reason import MigrationReason
from ..models.migration_step import MigrationStep
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_job_message_params import MigrationJobMessageParams


T = TypeVar("T", bound="MigrationJob")


@_attrs_define
class MigrationJob:
    """One site's move, from one fleet server to another.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (MigrationJobStatus): `holding` is the state the design turns on: the site is already served from the
            target and management operations are released, but the source copy still exists for its hold period. It is a
            synonym for neither `running` nor `succeeded`.
        step (MigrationStep): Which of the ten milestones of docs/88 §3 this job is on. A **machine key**: the console
            renders each through its own catalogue, so a staff screen reads correctly in every language. `rollback` is not a
            step of the plan — it is the compensation phase, reported with the position the run had reached.
        steps_done (int): Steps **finished**. A job executing its first step reports 0 — reading "1 of 10 · plan" while
            the plan step is still in flight would claim a step had succeeded that may be the very one about to fail.
        steps_total (int):
        reason (MigrationReason): Why a site is being moved. Five real triggers and they are not one problem (docs/88
            §1). Only `customer_request` lets an operator name the destination; the other four are the *product* and resolve
            through the pool predicate, because a hand-picked target is how a Footprint-Free site quietly lands on a
            mainstream box. `capacity` (more storage than the box holds) is pinned by the platform. `own_vps` and
            `own_vps_rollback` (docs/88 §11) are system-only — the move onto, and back from, the customer's own server; the
            admin move APIs refuse them as a request value.
        mode (MigrationMode): How the gap between the snapshot and the cutover is handled. The site keeps serving and
            the customer keeps writing throughout, so rows written after the snapshot are not carried by the restore.
            `fast_differential` closes that gap with a second sync immediately before the cutover; `consistent_readonly`
            makes the site read-only for the snapshot instead. ⛔ These are **not equivalent** and the choice is never made
            silently — a move that quietly loses the last four minutes of a shop's orders is discovered in a chargeback
            (docs/88 §4). `from_backup` (D32458) is for a server that is LOST: nothing is read from the source; the site is
            rebuilt on the target from its newest stored backup whose whole chain is intact, so everything written since
            that backup is lost (its age is audited as the RPO). Allowed only with reason `incident` or `decommission`,
            refused (422, naming them) when any selected site has no stored backup, and the only mode for which a non-
            customer move may pin `target_worker_id` (the replacement box). See docs/958.
        cut_over (bool): Whether this move is past the **point of no return** — the traffic has been moved and confirmed
            on live DNS. Derived from `cutover_confirmed_at` rather than from the status, because `holding` and `succeeded`
            are both past it.
        created_at (datetime.datetime):
        primary_domain (str | Unset):
        batch_id (None | Unset | UUID):
        source_worker_id (None | Unset | UUID):
        source_hostname (str | Unset):
        target_worker_id (None | Unset | UUID):
        target_hostname (str | Unset):
        cutover_confirmed_at (datetime.datetime | None | Unset):
        source_hold_until (datetime.datetime | None | Unset): When the source copy may be torn down. The source is kept
            after a confirmed cutover because a target that is subtly broken in a way the health probe does not catch
            surfaces hours later, from a customer, not from a probe.
        source_released_at (datetime.datetime | None | Unset):
        message (str | Unset): Why the move failed (or what it did), in English — the fallback when `message_code` is
            empty or the console has no label for it.
        message_code (str | Unset): A stable key for `message`, empty when the reason is free text. The console renders
            `mig.fail.<message_code>` with `message_params`. `settle_family_mismatch` (`family`, `address`) — a published
            address family still points elsewhere after the settle deadline; `settle_family_unreadable` (`family`) — that
            family could not be read from a public resolver; `own_vps_parity` — the own-server parity gate refused the
            cutover: `reasons` is up to three reason codes joined by `.` (`visual`, `visual_tooling`, `htaccess_unreadable`,
            `no_redirects`, `no_answer_target`, `no_answer_source`, `redirect_differs`, `login_target`, `login_both`), each
            with `r<i>_<name>` parameters (`r0_path`, `r0_got`, `r0_got_to`, `r0_want`, `r0_want_to`, `r0_paths`), rendered
            as `mig.parity.*`; `php_unavailable` (`version`, `offered` comma-separated) — the target's hosting package does
            not run the site's PHP version, rendered as the refusal key `refusal.sites.phpVersionNotInPackage`.
        message_params (MigrationJobMessageParams | Unset): The parameters `message_code` is rendered with.
        requested_by (str | Unset):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    site_id: UUID
    org_id: UUID
    status: MigrationJobStatus
    step: MigrationStep
    steps_done: int
    steps_total: int
    reason: MigrationReason
    mode: MigrationMode
    cut_over: bool
    created_at: datetime.datetime
    primary_domain: str | Unset = UNSET
    batch_id: None | Unset | UUID = UNSET
    source_worker_id: None | Unset | UUID = UNSET
    source_hostname: str | Unset = UNSET
    target_worker_id: None | Unset | UUID = UNSET
    target_hostname: str | Unset = UNSET
    cutover_confirmed_at: datetime.datetime | None | Unset = UNSET
    source_hold_until: datetime.datetime | None | Unset = UNSET
    source_released_at: datetime.datetime | None | Unset = UNSET
    message: str | Unset = UNSET
    message_code: str | Unset = UNSET
    message_params: MigrationJobMessageParams | Unset = UNSET
    requested_by: str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        org_id = str(self.org_id)

        status = self.status.value

        step = self.step.value

        steps_done = self.steps_done

        steps_total = self.steps_total

        reason = self.reason.value

        mode = self.mode.value

        cut_over = self.cut_over

        created_at = self.created_at.isoformat()

        primary_domain = self.primary_domain

        batch_id: None | str | Unset
        if isinstance(self.batch_id, Unset):
            batch_id = UNSET
        elif isinstance(self.batch_id, UUID):
            batch_id = str(self.batch_id)
        else:
            batch_id = self.batch_id

        source_worker_id: None | str | Unset
        if isinstance(self.source_worker_id, Unset):
            source_worker_id = UNSET
        elif isinstance(self.source_worker_id, UUID):
            source_worker_id = str(self.source_worker_id)
        else:
            source_worker_id = self.source_worker_id

        source_hostname = self.source_hostname

        target_worker_id: None | str | Unset
        if isinstance(self.target_worker_id, Unset):
            target_worker_id = UNSET
        elif isinstance(self.target_worker_id, UUID):
            target_worker_id = str(self.target_worker_id)
        else:
            target_worker_id = self.target_worker_id

        target_hostname = self.target_hostname

        cutover_confirmed_at: None | str | Unset
        if isinstance(self.cutover_confirmed_at, Unset):
            cutover_confirmed_at = UNSET
        elif isinstance(self.cutover_confirmed_at, datetime.datetime):
            cutover_confirmed_at = self.cutover_confirmed_at.isoformat()
        else:
            cutover_confirmed_at = self.cutover_confirmed_at

        source_hold_until: None | str | Unset
        if isinstance(self.source_hold_until, Unset):
            source_hold_until = UNSET
        elif isinstance(self.source_hold_until, datetime.datetime):
            source_hold_until = self.source_hold_until.isoformat()
        else:
            source_hold_until = self.source_hold_until

        source_released_at: None | str | Unset
        if isinstance(self.source_released_at, Unset):
            source_released_at = UNSET
        elif isinstance(self.source_released_at, datetime.datetime):
            source_released_at = self.source_released_at.isoformat()
        else:
            source_released_at = self.source_released_at

        message = self.message

        message_code = self.message_code

        message_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.message_params, Unset):
            message_params = self.message_params.to_dict()

        requested_by = self.requested_by

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "org_id": org_id,
                "status": status,
                "step": step,
                "steps_done": steps_done,
                "steps_total": steps_total,
                "reason": reason,
                "mode": mode,
                "cut_over": cut_over,
                "created_at": created_at,
            }
        )
        if primary_domain is not UNSET:
            field_dict["primary_domain"] = primary_domain
        if batch_id is not UNSET:
            field_dict["batch_id"] = batch_id
        if source_worker_id is not UNSET:
            field_dict["source_worker_id"] = source_worker_id
        if source_hostname is not UNSET:
            field_dict["source_hostname"] = source_hostname
        if target_worker_id is not UNSET:
            field_dict["target_worker_id"] = target_worker_id
        if target_hostname is not UNSET:
            field_dict["target_hostname"] = target_hostname
        if cutover_confirmed_at is not UNSET:
            field_dict["cutover_confirmed_at"] = cutover_confirmed_at
        if source_hold_until is not UNSET:
            field_dict["source_hold_until"] = source_hold_until
        if source_released_at is not UNSET:
            field_dict["source_released_at"] = source_released_at
        if message is not UNSET:
            field_dict["message"] = message
        if message_code is not UNSET:
            field_dict["message_code"] = message_code
        if message_params is not UNSET:
            field_dict["message_params"] = message_params
        if requested_by is not UNSET:
            field_dict["requested_by"] = requested_by
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_job_message_params import MigrationJobMessageParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        status = MigrationJobStatus(d.pop("status"))

        step = MigrationStep(d.pop("step"))

        steps_done = d.pop("steps_done")

        steps_total = d.pop("steps_total")

        reason = MigrationReason(d.pop("reason"))

        mode = MigrationMode(d.pop("mode"))

        cut_over = d.pop("cut_over")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        primary_domain = d.pop("primary_domain", UNSET)

        def _parse_batch_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                batch_id_type_1 = UUID(data)

                return batch_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        batch_id = _parse_batch_id(d.pop("batch_id", UNSET))

        def _parse_source_worker_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_worker_id_type_1 = UUID(data)

                return source_worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        source_worker_id = _parse_source_worker_id(d.pop("source_worker_id", UNSET))

        source_hostname = d.pop("source_hostname", UNSET)

        def _parse_target_worker_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_worker_id_type_1 = UUID(data)

                return target_worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        target_worker_id = _parse_target_worker_id(d.pop("target_worker_id", UNSET))

        target_hostname = d.pop("target_hostname", UNSET)

        def _parse_cutover_confirmed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cutover_confirmed_at_type_0 = datetime.datetime.fromisoformat(data)

                return cutover_confirmed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cutover_confirmed_at = _parse_cutover_confirmed_at(d.pop("cutover_confirmed_at", UNSET))

        def _parse_source_hold_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_hold_until_type_0 = datetime.datetime.fromisoformat(data)

                return source_hold_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        source_hold_until = _parse_source_hold_until(d.pop("source_hold_until", UNSET))

        def _parse_source_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_released_at_type_0 = datetime.datetime.fromisoformat(data)

                return source_released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        source_released_at = _parse_source_released_at(d.pop("source_released_at", UNSET))

        message = d.pop("message", UNSET)

        message_code = d.pop("message_code", UNSET)

        _message_params = d.pop("message_params", UNSET)
        message_params: MigrationJobMessageParams | Unset
        if isinstance(_message_params, Unset):
            message_params = UNSET
        else:
            message_params = MigrationJobMessageParams.from_dict(_message_params)

        requested_by = d.pop("requested_by", UNSET)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        migration_job = cls(
            id=id,
            site_id=site_id,
            org_id=org_id,
            status=status,
            step=step,
            steps_done=steps_done,
            steps_total=steps_total,
            reason=reason,
            mode=mode,
            cut_over=cut_over,
            created_at=created_at,
            primary_domain=primary_domain,
            batch_id=batch_id,
            source_worker_id=source_worker_id,
            source_hostname=source_hostname,
            target_worker_id=target_worker_id,
            target_hostname=target_hostname,
            cutover_confirmed_at=cutover_confirmed_at,
            source_hold_until=source_hold_until,
            source_released_at=source_released_at,
            message=message,
            message_code=message_code,
            message_params=message_params,
            requested_by=requested_by,
            started_at=started_at,
            finished_at=finished_at,
        )

        migration_job.additional_properties = d
        return migration_job

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
