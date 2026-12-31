from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ContainerBookingServiceInput")


@_attrs_define
class ContainerBookingServiceInput:
    """
    Attributes:
        name (str):
        minutes (int):
    """

    name: str
    minutes: int

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        minutes = self.minutes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "minutes": minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        minutes = d.pop("minutes")

        container_booking_service_input = cls(
            name=name,
            minutes=minutes,
        )

        return container_booking_service_input
