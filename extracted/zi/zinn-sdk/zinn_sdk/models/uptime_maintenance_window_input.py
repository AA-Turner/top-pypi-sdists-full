from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_maintenance_repeat import UptimeMaintenanceRepeat
from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeMaintenanceWindowInput")


@_attrs_define
class UptimeMaintenanceWindowInput:
    """
    Attributes:
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        title (str | Unset):
        monitor_id (None | Unset | UUID):
        repeat (UptimeMaintenanceRepeat | Unset):
        repeat_until (datetime.datetime | None | Unset):
    """

    starts_at: datetime.datetime
    ends_at: datetime.datetime
    title: str | Unset = UNSET
    monitor_id: None | Unset | UUID = UNSET
    repeat: UptimeMaintenanceRepeat | Unset = UNSET
    repeat_until: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        title = self.title

        monitor_id: None | str | Unset
        if isinstance(self.monitor_id, Unset):
            monitor_id = UNSET
        elif isinstance(self.monitor_id, UUID):
            monitor_id = str(self.monitor_id)
        else:
            monitor_id = self.monitor_id

        repeat: str | Unset = UNSET
        if not isinstance(self.repeat, Unset):
            repeat = self.repeat.value

        repeat_until: None | str | Unset
        if isinstance(self.repeat_until, Unset):
            repeat_until = UNSET
        elif isinstance(self.repeat_until, datetime.datetime):
            repeat_until = self.repeat_until.isoformat()
        else:
            repeat_until = self.repeat_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "starts_at": starts_at,
                "ends_at": ends_at,
            }
        )
        if title is not UNSET:
            field_dict["title"] = title
        if monitor_id is not UNSET:
            field_dict["monitor_id"] = monitor_id
        if repeat is not UNSET:
            field_dict["repeat"] = repeat
        if repeat_until is not UNSET:
            field_dict["repeat_until"] = repeat_until

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        title = d.pop("title", UNSET)

        def _parse_monitor_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                monitor_id_type_0 = UUID(data)

                return monitor_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        monitor_id = _parse_monitor_id(d.pop("monitor_id", UNSET))

        _repeat = d.pop("repeat", UNSET)
        repeat: UptimeMaintenanceRepeat | Unset
        if isinstance(_repeat, Unset):
            repeat = UNSET
        else:
            repeat = UptimeMaintenanceRepeat(_repeat)

        def _parse_repeat_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                repeat_until_type_0 = datetime.datetime.fromisoformat(data)

                return repeat_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        repeat_until = _parse_repeat_until(d.pop("repeat_until", UNSET))

        uptime_maintenance_window_input = cls(
            starts_at=starts_at,
            ends_at=ends_at,
            title=title,
            monitor_id=monitor_id,
            repeat=repeat,
            repeat_until=repeat_until,
        )

        uptime_maintenance_window_input.additional_properties = d
        return uptime_maintenance_window_input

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
