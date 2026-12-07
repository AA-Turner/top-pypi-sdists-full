from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_job_status import MigrationJobStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_region_move_dns_record_type_0 import SiteRegionMoveDnsRecordType0


T = TypeVar("T", bound="SiteRegionMove")


@_attrs_define
class SiteRegionMove:
    """A move of this site, as the customer sees it (no server is named).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        dns_record (None | SiteRegionMoveDnsRecordType0 | Unset): ANS-056: the one record the customer must set at their
            DNS host for a move whose DNS is held elsewhere; null for every other move. `value` is the new box's address,
            the same one the move waits to see on public DNS. `waiting_since` is set once the new copy is ready and the move
            waits; `seen_at` once public DNS answered it.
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
    dns_record: None | SiteRegionMoveDnsRecordType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_region_move_dns_record_type_0 import SiteRegionMoveDnsRecordType0  # noqa: PLC0415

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

        dns_record: dict[str, Any] | None | Unset
        if isinstance(self.dns_record, Unset):
            dns_record = UNSET
        elif isinstance(self.dns_record, SiteRegionMoveDnsRecordType0):
            dns_record = self.dns_record.to_dict()
        else:
            dns_record = self.dns_record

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
        if dns_record is not UNSET:
            field_dict["dns_record"] = dns_record

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_region_move_dns_record_type_0 import SiteRegionMoveDnsRecordType0  # noqa: PLC0415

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

        def _parse_dns_record(data: object) -> None | SiteRegionMoveDnsRecordType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dns_record_type_0 = SiteRegionMoveDnsRecordType0.from_dict(data)

                return dns_record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRegionMoveDnsRecordType0 | Unset, data)

        dns_record = _parse_dns_record(d.pop("dns_record", UNSET))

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
            dns_record=dns_record,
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
