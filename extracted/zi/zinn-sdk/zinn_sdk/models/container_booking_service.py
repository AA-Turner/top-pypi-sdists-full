from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ContainerBookingService")


@_attrs_define
class ContainerBookingService:
    """
    Attributes:
        id (UUID):
        name (str):
        minutes (int):
    """

    id: UUID
    name: str
    minutes: int

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        minutes = self.minutes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "minutes": minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        minutes = d.pop("minutes")

        container_booking_service = cls(
            id=id,
            name=name,
            minutes=minutes,
        )

        return container_booking_service
