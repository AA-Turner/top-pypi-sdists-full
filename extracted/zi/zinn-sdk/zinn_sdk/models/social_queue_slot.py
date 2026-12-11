from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialQueueSlot")


@_attrs_define
class SocialQueueSlot:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        weekday (int): 0 is Monday.
        time (str): HH:MM in the slot's own time zone.
        timezone (str):
    """

    id: UUID
    connection_id: UUID
    weekday: int
    time: str
    timezone: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        weekday = self.weekday

        time = self.time

        timezone = self.timezone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "weekday": weekday,
                "time": time,
                "timezone": timezone,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        weekday = d.pop("weekday")

        time = d.pop("time")

        timezone = d.pop("timezone")

        social_queue_slot = cls(
            id=id,
            connection_id=connection_id,
            weekday=weekday,
            time=time,
            timezone=timezone,
        )

        social_queue_slot.additional_properties = d
        return social_queue_slot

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
