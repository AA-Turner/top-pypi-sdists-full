from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.container_booking_staff_role import ContainerBookingStaffRole

if TYPE_CHECKING:
    from ..models.container_booking_time_off import ContainerBookingTimeOff


T = TypeVar("T", bound="ContainerBookingStaff")


@_attrs_define
class ContainerBookingStaff:
    """
    Attributes:
        id (UUID):
        email (str):
        name (str):
        role (ContainerBookingStaffRole):
        hours (list[list[int]]): Weekly working hours as `[weekday, from, to]`: Monday is 0, the times are minutes after
            midnight in the app's time zone. Empty means this person takes no bookings.
        time_off (list[ContainerBookingTimeOff]):
    """

    id: UUID
    email: str
    name: str
    role: ContainerBookingStaffRole
    hours: list[list[int]]
    time_off: list[ContainerBookingTimeOff]

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        name = self.name

        role = self.role.value

        hours = []
        for hours_item_data in self.hours:
            hours_item = hours_item_data

            hours.append(hours_item)

        time_off = []
        for time_off_item_data in self.time_off:
            time_off_item = time_off_item_data.to_dict()
            time_off.append(time_off_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "email": email,
                "name": name,
                "role": role,
                "hours": hours,
                "time_off": time_off,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_booking_time_off import ContainerBookingTimeOff  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        name = d.pop("name")

        role = ContainerBookingStaffRole(d.pop("role"))

        hours = []
        _hours = d.pop("hours")
        for hours_item_data in _hours:
            hours_item = cast(list[int], hours_item_data)

            hours.append(hours_item)

        time_off = []
        _time_off = d.pop("time_off")
        for time_off_item_data in _time_off:
            time_off_item = ContainerBookingTimeOff.from_dict(time_off_item_data)

            time_off.append(time_off_item)

        container_booking_staff = cls(
            id=id,
            email=email,
            name=name,
            role=role,
            hours=hours,
            time_off=time_off,
        )

        return container_booking_staff
