from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusPageSnapshotIncidentsItem")


@_attrs_define
class StatusPageSnapshotIncidentsItem:
    """
    Attributes:
        monitor (str | Unset):
        started_at (datetime.datetime | Unset):
        ended_at (datetime.datetime | None | Unset):
        duration_s (int | Unset):
        reason (str | Unset):
        ongoing (bool | Unset):
    """

    monitor: str | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    ended_at: datetime.datetime | None | Unset = UNSET
    duration_s: int | Unset = UNSET
    reason: str | Unset = UNSET
    ongoing: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        monitor = self.monitor

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        ended_at: None | str | Unset
        if isinstance(self.ended_at, Unset):
            ended_at = UNSET
        elif isinstance(self.ended_at, datetime.datetime):
            ended_at = self.ended_at.isoformat()
        else:
            ended_at = self.ended_at

        duration_s = self.duration_s

        reason = self.reason

        ongoing = self.ongoing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if monitor is not UNSET:
            field_dict["monitor"] = monitor
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if ended_at is not UNSET:
            field_dict["ended_at"] = ended_at
        if duration_s is not UNSET:
            field_dict["duration_s"] = duration_s
        if reason is not UNSET:
            field_dict["reason"] = reason
        if ongoing is not UNSET:
            field_dict["ongoing"] = ongoing

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        monitor = d.pop("monitor", UNSET)

        _started_at = d.pop("started_at", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        def _parse_ended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ended_at = _parse_ended_at(d.pop("ended_at", UNSET))

        duration_s = d.pop("duration_s", UNSET)

        reason = d.pop("reason", UNSET)

        ongoing = d.pop("ongoing", UNSET)

        status_page_snapshot_incidents_item = cls(
            monitor=monitor,
            started_at=started_at,
            ended_at=ended_at,
            duration_s=duration_s,
            reason=reason,
            ongoing=ongoing,
        )

        status_page_snapshot_incidents_item.additional_properties = d
        return status_page_snapshot_incidents_item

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
