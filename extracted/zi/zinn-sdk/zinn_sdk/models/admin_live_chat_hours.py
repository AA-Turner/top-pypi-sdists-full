from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_live_chat_hours_mode import AdminLiveChatHoursMode

if TYPE_CHECKING:
    from ..models.chat_office_hours import ChatOfficeHours


T = TypeVar("T", bound="AdminLiveChatHours")


@_attrs_define
class AdminLiveChatHours:
    """
    Attributes:
        mode (AdminLiveChatHoursMode):
        hours (ChatOfficeHours): `{"tz": "Europe/London", "days": {"mon": ["09:00", "17:00"], ...}}`.
        person_available (bool): Whether visitors are offered "Talk to a person" right now.
        staff_online (bool): Whether a member of staff has the live-chat screen open.
    """

    mode: AdminLiveChatHoursMode
    hours: ChatOfficeHours
    person_available: bool
    staff_online: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        hours = self.hours.to_dict()

        person_available = self.person_available

        staff_online = self.staff_online

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "hours": hours,
                "person_available": person_available,
                "staff_online": staff_online,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_office_hours import ChatOfficeHours  # noqa: PLC0415

        d = dict(src_dict)
        mode = AdminLiveChatHoursMode(d.pop("mode"))

        hours = ChatOfficeHours.from_dict(d.pop("hours"))

        person_available = d.pop("person_available")

        staff_online = d.pop("staff_online")

        admin_live_chat_hours = cls(
            mode=mode,
            hours=hours,
            person_available=person_available,
            staff_online=staff_online,
        )

        admin_live_chat_hours.additional_properties = d
        return admin_live_chat_hours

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
