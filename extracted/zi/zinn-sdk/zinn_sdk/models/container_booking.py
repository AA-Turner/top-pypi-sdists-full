from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.container_booking_reason import ContainerBookingReason

if TYPE_CHECKING:
    from ..models.container_booking_service import ContainerBookingService
    from ..models.container_booking_staff import ContainerBookingStaff


T = TypeVar("T", bound="ContainerBooking")


@_attrs_define
class ContainerBooking:
    """
    Attributes:
        available (bool):
        reason (ContainerBookingReason):
        enabled (bool):
        time_zone (str): IANA name such as Europe/London
        reminder_hours (int): Hours before the visit; 0 sends no reminder
        notice_minutes (int): The shortest time from booking to appointment in minutes
        days_ahead (int): How far ahead visitors can book
        booking_url (str):
        staff_url (str):
        services (list[ContainerBookingService]):
        staff (list[ContainerBookingStaff]):
        upcoming (int):
    """

    available: bool
    reason: ContainerBookingReason
    enabled: bool
    time_zone: str
    reminder_hours: int
    notice_minutes: int
    days_ahead: int
    booking_url: str
    staff_url: str
    services: list[ContainerBookingService]
    staff: list[ContainerBookingStaff]
    upcoming: int

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        enabled = self.enabled

        time_zone = self.time_zone

        reminder_hours = self.reminder_hours

        notice_minutes = self.notice_minutes

        days_ahead = self.days_ahead

        booking_url = self.booking_url

        staff_url = self.staff_url

        services = []
        for services_item_data in self.services:
            services_item = services_item_data.to_dict()
            services.append(services_item)

        staff = []
        for staff_item_data in self.staff:
            staff_item = staff_item_data.to_dict()
            staff.append(staff_item)

        upcoming = self.upcoming

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "enabled": enabled,
                "time_zone": time_zone,
                "reminder_hours": reminder_hours,
                "notice_minutes": notice_minutes,
                "days_ahead": days_ahead,
                "booking_url": booking_url,
                "staff_url": staff_url,
                "services": services,
                "staff": staff,
                "upcoming": upcoming,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_booking_service import ContainerBookingService  # noqa: PLC0415
        from ..models.container_booking_staff import ContainerBookingStaff  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = ContainerBookingReason(d.pop("reason"))

        enabled = d.pop("enabled")

        time_zone = d.pop("time_zone")

        reminder_hours = d.pop("reminder_hours")

        notice_minutes = d.pop("notice_minutes")

        days_ahead = d.pop("days_ahead")

        booking_url = d.pop("booking_url")

        staff_url = d.pop("staff_url")

        services = []
        _services = d.pop("services")
        for services_item_data in _services:
            services_item = ContainerBookingService.from_dict(services_item_data)

            services.append(services_item)

        staff = []
        _staff = d.pop("staff")
        for staff_item_data in _staff:
            staff_item = ContainerBookingStaff.from_dict(staff_item_data)

            staff.append(staff_item)

        upcoming = d.pop("upcoming")

        container_booking = cls(
            available=available,
            reason=reason,
            enabled=enabled,
            time_zone=time_zone,
            reminder_hours=reminder_hours,
            notice_minutes=notice_minutes,
            days_ahead=days_ahead,
            booking_url=booking_url,
            staff_url=staff_url,
            services=services,
            staff=staff,
            upcoming=upcoming,
        )

        return container_booking
