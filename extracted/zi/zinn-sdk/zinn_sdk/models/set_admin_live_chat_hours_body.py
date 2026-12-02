from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_admin_live_chat_hours_body_mode import SetAdminLiveChatHoursBodyMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_office_hours import ChatOfficeHours


T = TypeVar("T", bound="SetAdminLiveChatHoursBody")


@_attrs_define
class SetAdminLiveChatHoursBody:
    """
    Attributes:
        mode (SetAdminLiveChatHoursBodyMode):
        hours (ChatOfficeHours | Unset): `{"tz": "Europe/London", "days": {"mon": ["09:00", "17:00"], ...}}`.
    """

    mode: SetAdminLiveChatHoursBodyMode
    hours: ChatOfficeHours | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        hours: dict[str, Any] | Unset = UNSET
        if not isinstance(self.hours, Unset):
            hours = self.hours.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
            }
        )
        if hours is not UNSET:
            field_dict["hours"] = hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_office_hours import ChatOfficeHours  # noqa: PLC0415

        d = dict(src_dict)
        mode = SetAdminLiveChatHoursBodyMode(d.pop("mode"))

        _hours = d.pop("hours", UNSET)
        hours: ChatOfficeHours | Unset
        if isinstance(_hours, Unset):
            hours = UNSET
        else:
            hours = ChatOfficeHours.from_dict(_hours)

        set_admin_live_chat_hours_body = cls(
            mode=mode,
            hours=hours,
        )

        set_admin_live_chat_hours_body.additional_properties = d
        return set_admin_live_chat_hours_body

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
