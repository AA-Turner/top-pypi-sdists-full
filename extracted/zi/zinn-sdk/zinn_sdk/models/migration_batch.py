from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_batch_status import MigrationBatchStatus
from ..models.migration_mode import MigrationMode
from ..models.migration_reason import MigrationReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="MigrationBatch")


@_attrs_define
class MigrationBatch:
    """A named set of moves with one reason. A batch is a queue, not a transaction.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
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
        status (MigrationBatchStatus): `draft` is created-but-not-started. `paused` and `cancelled` stop **new** jobs
            and let running ones finish.
        total (int):
        created_at (datetime.datetime):
        source_worker_id (None | Unset | UUID):
        source_hostname (str | Unset):
        target_worker_id (None | Unset | UUID):
        concurrency (int | Unset): How many moves may run at once **off one source worker**. Counted per source rather
            than per batch, so two batches emptying two different boxes do not queue behind each other and two drawing from
            the same box do not each get the full ceiling.
        source_hold_hours (int | Unset):
        pending (int | Unset):
        running (int | Unset):
        holding (int | Unset):
        succeeded (int | Unset):
        failed (int | Unset):
        cancelled (int | Unset):
        created_by (str | Unset):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    name: str
    reason: MigrationReason
    mode: MigrationMode
    status: MigrationBatchStatus
    total: int
    created_at: datetime.datetime
    source_worker_id: None | Unset | UUID = UNSET
    source_hostname: str | Unset = UNSET
    target_worker_id: None | Unset | UUID = UNSET
    concurrency: int | Unset = UNSET
    source_hold_hours: int | Unset = UNSET
    pending: int | Unset = UNSET
    running: int | Unset = UNSET
    holding: int | Unset = UNSET
    succeeded: int | Unset = UNSET
    failed: int | Unset = UNSET
    cancelled: int | Unset = UNSET
    created_by: str | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        reason = self.reason.value

        mode = self.mode.value

        status = self.status.value

        total = self.total

        created_at = self.created_at.isoformat()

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

        concurrency = self.concurrency

        source_hold_hours = self.source_hold_hours

        pending = self.pending

        running = self.running

        holding = self.holding

        succeeded = self.succeeded

        failed = self.failed

        cancelled = self.cancelled

        created_by = self.created_by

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
                "name": name,
                "reason": reason,
                "mode": mode,
                "status": status,
                "total": total,
                "created_at": created_at,
            }
        )
        if source_worker_id is not UNSET:
            field_dict["source_worker_id"] = source_worker_id
        if source_hostname is not UNSET:
            field_dict["source_hostname"] = source_hostname
        if target_worker_id is not UNSET:
            field_dict["target_worker_id"] = target_worker_id
        if concurrency is not UNSET:
            field_dict["concurrency"] = concurrency
        if source_hold_hours is not UNSET:
            field_dict["source_hold_hours"] = source_hold_hours
        if pending is not UNSET:
            field_dict["pending"] = pending
        if running is not UNSET:
            field_dict["running"] = running
        if holding is not UNSET:
            field_dict["holding"] = holding
        if succeeded is not UNSET:
            field_dict["succeeded"] = succeeded
        if failed is not UNSET:
            field_dict["failed"] = failed
        if cancelled is not UNSET:
            field_dict["cancelled"] = cancelled
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        reason = MigrationReason(d.pop("reason"))

        mode = MigrationMode(d.pop("mode"))

        status = MigrationBatchStatus(d.pop("status"))

        total = d.pop("total")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        concurrency = d.pop("concurrency", UNSET)

        source_hold_hours = d.pop("source_hold_hours", UNSET)

        pending = d.pop("pending", UNSET)

        running = d.pop("running", UNSET)

        holding = d.pop("holding", UNSET)

        succeeded = d.pop("succeeded", UNSET)

        failed = d.pop("failed", UNSET)

        cancelled = d.pop("cancelled", UNSET)

        created_by = d.pop("created_by", UNSET)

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

        migration_batch = cls(
            id=id,
            name=name,
            reason=reason,
            mode=mode,
            status=status,
            total=total,
            created_at=created_at,
            source_worker_id=source_worker_id,
            source_hostname=source_hostname,
            target_worker_id=target_worker_id,
            concurrency=concurrency,
            source_hold_hours=source_hold_hours,
            pending=pending,
            running=running,
            holding=holding,
            succeeded=succeeded,
            failed=failed,
            cancelled=cancelled,
            created_by=created_by,
            started_at=started_at,
            finished_at=finished_at,
        )

        migration_batch.additional_properties = d
        return migration_batch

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
