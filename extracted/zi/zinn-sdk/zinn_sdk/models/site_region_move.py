from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_job_status import MigrationJobStatus

T = TypeVar("T", bound="SiteRegionMove")


@_attrs_define
class SiteRegionMove:
    """A move of this site, as the customer sees it (no server is named).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (MigrationJobStatus): `holding` is the state the design turns on: the site is already served from the
            target and management operations are released, but the source copy still exists for its hold period. It is a
            synonym for neither `running` nor `succeeded`.
        step (str):
        steps_done (int):
        steps_total (int):
        target_region (str):
        source_hold_until (datetime.datetime | None):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    status: MigrationJobStatus
    step: str
    steps_done: int
    steps_total: int
    target_region: str
    source_hold_until: datetime.datetime | None
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        step = self.step

        steps_done = self.steps_done

        steps_total = self.steps_total

        target_region = self.target_region

        source_hold_until: None | str
        if isinstance(self.source_hold_until, datetime.datetime):
            source_hold_until = self.source_hold_until.isoformat()
        else:
            source_hold_until = self.source_hold_until

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "step": step,
                "steps_done": steps_done,
                "steps_total": steps_total,
                "target_region": target_region,
                "source_hold_until": source_hold_until,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = MigrationJobStatus(d.pop("status"))

        step = d.pop("step")

        steps_done = d.pop("steps_done")

        steps_total = d.pop("steps_total")

        target_region = d.pop("target_region")

        def _parse_source_hold_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_hold_until_type_0 = datetime.datetime.fromisoformat(data)

                return source_hold_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        source_hold_until = _parse_source_hold_until(d.pop("source_hold_until"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        site_region_move = cls(
            id=id,
            status=status,
            step=step,
            steps_done=steps_done,
            steps_total=steps_total,
            target_region=target_region,
            source_hold_until=source_hold_until,
            created_at=created_at,
            finished_at=finished_at,
        )

        site_region_move.additional_properties = d
        return site_region_move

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
