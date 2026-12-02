from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_floating_ip_family import ComputeFloatingIpFamily
from ..models.compute_floating_ip_status import ComputeFloatingIpStatus

T = TypeVar("T", bound="ComputeFloatingIp")


@_attrs_define
class ComputeFloatingIp:
    """A floating address held on one of the organisation's machines (W43-49, `docs/689`).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        family (ComputeFloatingIpFamily):
        status (ComputeFloatingIpStatus):
        address (str): The address, or the routed /64 for IPv6. Blank until reserved.
        home_zone (str):
        monthly_price_minor (int): What the customer pays per month, in minor units of `currency`.
        currency (str):
        message (str):
        created_at (datetime.datetime):
    """

    id: UUID
    server_id: UUID
    family: ComputeFloatingIpFamily
    status: ComputeFloatingIpStatus
    address: str
    home_zone: str
    monthly_price_minor: int
    currency: str
    message: str
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        server_id = str(self.server_id)

        family = self.family.value

        status = self.status.value

        address = self.address

        home_zone = self.home_zone

        monthly_price_minor = self.monthly_price_minor

        currency = self.currency

        message = self.message

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "server_id": server_id,
                "family": family,
                "status": status,
                "address": address,
                "home_zone": home_zone,
                "monthly_price_minor": monthly_price_minor,
                "currency": currency,
                "message": message,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        server_id = UUID(d.pop("server_id"))

        family = ComputeFloatingIpFamily(d.pop("family"))

        status = ComputeFloatingIpStatus(d.pop("status"))

        address = d.pop("address")

        home_zone = d.pop("home_zone")

        monthly_price_minor = d.pop("monthly_price_minor")

        currency = d.pop("currency")

        message = d.pop("message")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        compute_floating_ip = cls(
            id=id,
            server_id=server_id,
            family=family,
            status=status,
            address=address,
            home_zone=home_zone,
            monthly_price_minor=monthly_price_minor,
            currency=currency,
            message=message,
            created_at=created_at,
        )

        return compute_floating_ip
