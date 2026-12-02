from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_volume_status import ComputeVolumeStatus

T = TypeVar("T", bound="ComputeVolume")


@_attrs_define
class ComputeVolume:
    """One block-storage volume attached to a server (DOSELL3). ⛔ The provider's cost is never returned.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        label (str):
        size_gib (int):
        status (ComputeVolumeStatus):
        home_zone (str):
        monthly_price_minor (int): What the customer pays per month, minor units of `currency`.
        currency (str):
        created_at (datetime.datetime):
    """

    id: UUID
    server_id: UUID
    label: str
    size_gib: int
    status: ComputeVolumeStatus
    home_zone: str
    monthly_price_minor: int
    currency: str
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        server_id = str(self.server_id)

        label = self.label

        size_gib = self.size_gib

        status = self.status.value

        home_zone = self.home_zone

        monthly_price_minor = self.monthly_price_minor

        currency = self.currency

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "server_id": server_id,
                "label": label,
                "size_gib": size_gib,
                "status": status,
                "home_zone": home_zone,
                "monthly_price_minor": monthly_price_minor,
                "currency": currency,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        server_id = UUID(d.pop("server_id"))

        label = d.pop("label")

        size_gib = d.pop("size_gib")

        status = ComputeVolumeStatus(d.pop("status"))

        home_zone = d.pop("home_zone")

        monthly_price_minor = d.pop("monthly_price_minor")

        currency = d.pop("currency")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        compute_volume = cls(
            id=id,
            server_id=server_id,
            label=label,
            size_gib=size_gib,
            status=status,
            home_zone=home_zone,
            monthly_price_minor=monthly_price_minor,
            currency=currency,
            created_at=created_at,
        )

        return compute_volume
