from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.container_booking_staff_input_role import ContainerBookingStaffInputRole

T = TypeVar("T", bound="ContainerBookingStaffInput")


@_attrs_define
class ContainerBookingStaffInput:
    """
    Attributes:
        email (str):
        name (str):
        role (ContainerBookingStaffInputRole):
        hours (list[list[int]]): Weekly working hours as `[weekday, from, to]`: Monday is 0, the times are minutes after
            midnight in the app's time zone. Empty means this person takes no bookings.
    """

    email: str
    name: str
    role: ContainerBookingStaffInputRole
    hours: list[list[int]]

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        name = self.name

        role = self.role.value

        hours = []
        for hours_item_data in self.hours:
            hours_item = hours_item_data

            hours.append(hours_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "name": name,
                "role": role,
                "hours": hours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        name = d.pop("name")

        role = ContainerBookingStaffInputRole(d.pop("role"))

        hours = []
        _hours = d.pop("hours")
        for hours_item_data in _hours:
            hours_item = cast(list[int], hours_item_data)

            hours.append(hours_item)

        container_booking_staff_input = cls(
            email=email,
            name=name,
            role=role,
            hours=hours,
        )

        return container_booking_staff_input
