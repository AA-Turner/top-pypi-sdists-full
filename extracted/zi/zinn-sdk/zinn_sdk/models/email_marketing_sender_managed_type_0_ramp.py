from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingSenderManagedType0Ramp")


@_attrs_define
class EmailMarketingSenderManagedType0Ramp:
    """
    Attributes:
        day (int):
        cap_today (int | None): Null once the ramp has no ceiling.
        sent_today (int):
        room_today (int | None):
    """

    day: int
    cap_today: int | None
    sent_today: int
    room_today: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day

        cap_today: int | None
        cap_today = self.cap_today

        sent_today = self.sent_today

        room_today: int | None
        room_today = self.room_today

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "cap_today": cap_today,
                "sent_today": sent_today,
                "room_today": room_today,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = d.pop("day")

        def _parse_cap_today(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cap_today = _parse_cap_today(d.pop("cap_today"))

        sent_today = d.pop("sent_today")

        def _parse_room_today(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        room_today = _parse_room_today(d.pop("room_today"))

        email_marketing_sender_managed_type_0_ramp = cls(
            day=day,
            cap_today=cap_today,
            sent_today=sent_today,
            room_today=room_today,
        )

        email_marketing_sender_managed_type_0_ramp.additional_properties = d
        return email_marketing_sender_managed_type_0_ramp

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
