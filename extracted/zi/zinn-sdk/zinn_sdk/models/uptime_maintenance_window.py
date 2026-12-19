from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_maintenance_repeat import UptimeMaintenanceRepeat

T = TypeVar("T", bound="UptimeMaintenanceWindow")


@_attrs_define
class UptimeMaintenanceWindow:
    """
    Attributes:
        id (UUID):
        monitor_id (None | UUID): null = every monitor in the organisation.
        title (str):
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        repeat (UptimeMaintenanceRepeat):
        repeat_until (datetime.datetime | None):
        next_starts_at (datetime.datetime | None):
        next_ends_at (datetime.datetime | None):
        active (bool):
    """

    id: UUID
    monitor_id: None | UUID
    title: str
    starts_at: datetime.datetime
    ends_at: datetime.datetime
    repeat: UptimeMaintenanceRepeat
    repeat_until: datetime.datetime | None
    next_starts_at: datetime.datetime | None
    next_ends_at: datetime.datetime | None
    active: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        monitor_id: None | str
        if isinstance(self.monitor_id, UUID):
            monitor_id = str(self.monitor_id)
        else:
            monitor_id = self.monitor_id

        title = self.title

        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        repeat = self.repeat.value

        repeat_until: None | str
        if isinstance(self.repeat_until, datetime.datetime):
            repeat_until = self.repeat_until.isoformat()
        else:
            repeat_until = self.repeat_until

        next_starts_at: None | str
        if isinstance(self.next_starts_at, datetime.datetime):
            next_starts_at = self.next_starts_at.isoformat()
        else:
            next_starts_at = self.next_starts_at

        next_ends_at: None | str
        if isinstance(self.next_ends_at, datetime.datetime):
            next_ends_at = self.next_ends_at.isoformat()
        else:
            next_ends_at = self.next_ends_at

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "monitor_id": monitor_id,
                "title": title,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "repeat": repeat,
                "repeat_until": repeat_until,
                "next_starts_at": next_starts_at,
                "next_ends_at": next_ends_at,
                "active": active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_monitor_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                monitor_id_type_0 = UUID(data)

                return monitor_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        monitor_id = _parse_monitor_id(d.pop("monitor_id"))

        title = d.pop("title")

        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        repeat = UptimeMaintenanceRepeat(d.pop("repeat"))

        def _parse_repeat_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                repeat_until_type_0 = datetime.datetime.fromisoformat(data)

                return repeat_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        repeat_until = _parse_repeat_until(d.pop("repeat_until"))

        def _parse_next_starts_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_starts_at = _parse_next_starts_at(d.pop("next_starts_at"))

        def _parse_next_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_ends_at = _parse_next_ends_at(d.pop("next_ends_at"))

        active = d.pop("active")

        uptime_maintenance_window = cls(
            id=id,
            monitor_id=monitor_id,
            title=title,
            starts_at=starts_at,
            ends_at=ends_at,
            repeat=repeat,
            repeat_until=repeat_until,
            next_starts_at=next_starts_at,
            next_ends_at=next_ends_at,
            active=active,
        )

        uptime_maintenance_window.additional_properties = d
        return uptime_maintenance_window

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
