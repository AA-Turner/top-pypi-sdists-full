from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerBookingServiceChange")


@_attrs_define
class ContainerBookingServiceChange:
    """
    Attributes:
        name (str | Unset):
        minutes (int | Unset):
    """

    name: str | Unset = UNSET
    minutes: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        minutes = self.minutes

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if minutes is not UNSET:
            field_dict["minutes"] = minutes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        minutes = d.pop("minutes", UNSET)

        container_booking_service_change = cls(
            name=name,
            minutes=minutes,
        )

        return container_booking_service_change
