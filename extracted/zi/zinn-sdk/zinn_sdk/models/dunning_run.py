from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DunningRun")


@_attrs_define
class DunningRun:
    """One org's journey up one ladder, chasing one unpaid thing.

    Attributes:
        id (UUID):
        org_id (UUID):
        subject_kind (str):
        subject_id (UUID):
        status (str):
        steps_taken (int): Rungs executed so far — also the index of the next one.
        steps_total (int): Rungs on the PINNED version, not the policy's current one.
        started_at (datetime.datetime):
        org_name (str | Unset): Resolved for the staff screen. Empty when the org has since been deleted — the run still
            matters, so it is shown rather than dropped.
        policy_code (str | Unset):
        policy_version (int | Unset):
        resolved_at (datetime.datetime | None | Unset):
        next_step_due_at (datetime.datetime | None | Unset): When the next rung was due, from the run's own pinned
            `after_days`. `null` when the run is not running or has climbed every rung.
        stalled_days (int | None | Unset): Days the next rung is overdue past a one-day grace, or `null` when it is not.
            "running" is a stored status; this is the comparison with the ladder's own timetable that the status cannot make
            (W39-U, 2026-09-05).
    """

    id: UUID
    org_id: UUID
    subject_kind: str
    subject_id: UUID
    status: str
    steps_taken: int
    steps_total: int
    started_at: datetime.datetime
    org_name: str | Unset = UNSET
    policy_code: str | Unset = UNSET
    policy_version: int | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    next_step_due_at: datetime.datetime | None | Unset = UNSET
    stalled_days: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        subject_kind = self.subject_kind

        subject_id = str(self.subject_id)

        status = self.status

        steps_taken = self.steps_taken

        steps_total = self.steps_total

        started_at = self.started_at.isoformat()

        org_name = self.org_name

        policy_code = self.policy_code

        policy_version = self.policy_version

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        next_step_due_at: None | str | Unset
        if isinstance(self.next_step_due_at, Unset):
            next_step_due_at = UNSET
        elif isinstance(self.next_step_due_at, datetime.datetime):
            next_step_due_at = self.next_step_due_at.isoformat()
        else:
            next_step_due_at = self.next_step_due_at

        stalled_days: int | None | Unset
        if isinstance(self.stalled_days, Unset):
            stalled_days = UNSET
        else:
            stalled_days = self.stalled_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "subject_kind": subject_kind,
                "subject_id": subject_id,
                "status": status,
                "steps_taken": steps_taken,
                "steps_total": steps_total,
                "started_at": started_at,
            }
        )
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if policy_code is not UNSET:
            field_dict["policy_code"] = policy_code
        if policy_version is not UNSET:
            field_dict["policy_version"] = policy_version
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if next_step_due_at is not UNSET:
            field_dict["next_step_due_at"] = next_step_due_at
        if stalled_days is not UNSET:
            field_dict["stalled_days"] = stalled_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        subject_kind = d.pop("subject_kind")

        subject_id = UUID(d.pop("subject_id"))

        status = d.pop("status")

        steps_taken = d.pop("steps_taken")

        steps_total = d.pop("steps_total")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        org_name = d.pop("org_name", UNSET)

        policy_code = d.pop("policy_code", UNSET)

        policy_version = d.pop("policy_version", UNSET)

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        def _parse_next_step_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_step_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_step_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_step_due_at = _parse_next_step_due_at(d.pop("next_step_due_at", UNSET))

        def _parse_stalled_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        stalled_days = _parse_stalled_days(d.pop("stalled_days", UNSET))

        dunning_run = cls(
            id=id,
            org_id=org_id,
            subject_kind=subject_kind,
            subject_id=subject_id,
            status=status,
            steps_taken=steps_taken,
            steps_total=steps_total,
            started_at=started_at,
            org_name=org_name,
            policy_code=policy_code,
            policy_version=policy_version,
            resolved_at=resolved_at,
            next_step_due_at=next_step_due_at,
            stalled_days=stalled_days,
        )

        dunning_run.additional_properties = d
        return dunning_run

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
