from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_office_hours_days import ChatOfficeHoursDays


T = TypeVar("T", bound="ChatOfficeHours")


@_attrs_define
class ChatOfficeHours:
    """`{"tz": "Europe/London", "days": {"mon": ["09:00", "17:00"], ...}}`.

    Attributes:
        tz (str | Unset):
        days (ChatOfficeHoursDays | Unset):
    """

    tz: str | Unset = UNSET
    days: ChatOfficeHoursDays | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tz = self.tz

        days: dict[str, Any] | Unset = UNSET
        if not isinstance(self.days, Unset):
            days = self.days.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if tz is not UNSET:
            field_dict["tz"] = tz
        if days is not UNSET:
            field_dict["days"] = days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_office_hours_days import ChatOfficeHoursDays  # noqa: PLC0415

        d = dict(src_dict)
        tz = d.pop("tz", UNSET)

        _days = d.pop("days", UNSET)
        days: ChatOfficeHoursDays | Unset
        if isinstance(_days, Unset):
            days = UNSET
        else:
            days = ChatOfficeHoursDays.from_dict(_days)

        chat_office_hours = cls(
            tz=tz,
            days=days,
        )

        chat_office_hours.additional_properties = d
        return chat_office_hours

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
