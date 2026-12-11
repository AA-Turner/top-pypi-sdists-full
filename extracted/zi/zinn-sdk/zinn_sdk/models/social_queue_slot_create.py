from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialQueueSlotCreate")


@_attrs_define
class SocialQueueSlotCreate:
    """
    Attributes:
        connection_id (UUID):
        weekday (int):
        time (str): HH:MM
        org_id (UUID | Unset):
        timezone (str | Unset):
    """

    connection_id: UUID
    weekday: int
    time: str
    org_id: UUID | Unset = UNSET
    timezone: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        weekday = self.weekday

        time = self.time

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        timezone = self.timezone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "weekday": weekday,
                "time": time,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if timezone is not UNSET:
            field_dict["timezone"] = timezone

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        weekday = d.pop("weekday")

        time = d.pop("time")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        timezone = d.pop("timezone", UNSET)

        social_queue_slot_create = cls(
            connection_id=connection_id,
            weekday=weekday,
            time=time,
            org_id=org_id,
            timezone=timezone,
        )

        social_queue_slot_create.additional_properties = d
        return social_queue_slot_create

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
