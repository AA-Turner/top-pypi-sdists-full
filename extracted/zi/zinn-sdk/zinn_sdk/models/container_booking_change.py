from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerBookingChange")


@_attrs_define
class ContainerBookingChange:
    """
    Attributes:
        enabled (bool | Unset):
        time_zone (str | Unset): IANA name such as Europe/London
        reminder_hours (int | Unset): Hours before the visit; 0 sends no reminder
        notice_minutes (int | Unset): The shortest time from booking to appointment in minutes
        days_ahead (int | Unset): How far ahead visitors can book
    """

    enabled: bool | Unset = UNSET
    time_zone: str | Unset = UNSET
    reminder_hours: int | Unset = UNSET
    notice_minutes: int | Unset = UNSET
    days_ahead: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        time_zone = self.time_zone

        reminder_hours = self.reminder_hours

        notice_minutes = self.notice_minutes

        days_ahead = self.days_ahead

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if reminder_hours is not UNSET:
            field_dict["reminder_hours"] = reminder_hours
        if notice_minutes is not UNSET:
            field_dict["notice_minutes"] = notice_minutes
        if days_ahead is not UNSET:
            field_dict["days_ahead"] = days_ahead

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        reminder_hours = d.pop("reminder_hours", UNSET)

        notice_minutes = d.pop("notice_minutes", UNSET)

        days_ahead = d.pop("days_ahead", UNSET)

        container_booking_change = cls(
            enabled=enabled,
            time_zone=time_zone,
            reminder_hours=reminder_hours,
            notice_minutes=notice_minutes,
            days_ahead=days_ahead,
        )

        return container_booking_change
