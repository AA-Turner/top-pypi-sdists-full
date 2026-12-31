from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ContainerBookingRow")


@_attrs_define
class ContainerBookingRow:
    """
    Attributes:
        id (UUID):
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        service (str):
        staff (str):
        visitor (str):
    """

    id: UUID
    starts_at: datetime.datetime
    ends_at: datetime.datetime
    service: str
    staff: str
    visitor: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        service = self.service

        staff = self.staff

        visitor = self.visitor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "service": service,
                "staff": staff,
                "visitor": visitor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        service = d.pop("service")

        staff = d.pop("staff")

        visitor = d.pop("visitor")

        container_booking_row = cls(
            id=id,
            starts_at=starts_at,
            ends_at=ends_at,
            service=service,
            staff=staff,
            visitor=visitor,
        )

        return container_booking_row
