from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.container_booking_staff_change_role import ContainerBookingStaffChangeRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerBookingStaffChange")


@_attrs_define
class ContainerBookingStaffChange:
    """
    Attributes:
        name (str | Unset):
        role (ContainerBookingStaffChangeRole | Unset):
        hours (list[list[int]] | Unset): Weekly working hours as `[weekday, from, to]`: Monday is 0, the times are
            minutes after midnight in the app's time zone. Empty means this person takes no bookings.
    """

    name: str | Unset = UNSET
    role: ContainerBookingStaffChangeRole | Unset = UNSET
    hours: list[list[int]] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        role: str | Unset = UNSET
        if not isinstance(self.role, Unset):
            role = self.role.value

        hours: list[list[int]] | Unset = UNSET
        if not isinstance(self.hours, Unset):
            hours = []
            for hours_item_data in self.hours:
                hours_item = hours_item_data

                hours.append(hours_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if role is not UNSET:
            field_dict["role"] = role
        if hours is not UNSET:
            field_dict["hours"] = hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _role = d.pop("role", UNSET)
        role: ContainerBookingStaffChangeRole | Unset
        if isinstance(_role, Unset):
            role = UNSET
        else:
            role = ContainerBookingStaffChangeRole(_role)

        _hours = d.pop("hours", UNSET)
        hours: list[list[int]] | Unset = UNSET
        if _hours is not UNSET:
            hours = []
            for hours_item_data in _hours:
                hours_item = cast(list[int], hours_item_data)

                hours.append(hours_item)

        container_booking_staff_change = cls(
            name=name,
            role=role,
            hours=hours,
        )

        return container_booking_staff_change
