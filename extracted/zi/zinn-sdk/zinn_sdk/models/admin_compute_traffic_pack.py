from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_compute_traffic_pack_status import AdminComputeTrafficPackStatus

T = TypeVar("T", bound="AdminComputeTrafficPack")


@_attrs_define
class AdminComputeTrafficPack:
    """A traffic pack as staff see it, with the org and server it belongs to.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        period (str):
        tb (int):
        unit_price_minor (int):
        net_minor (int):
        currency (str):
        status (AdminComputeTrafficPackStatus):
        order_id (None | UUID):
        created_at (datetime.datetime):
        activated_at (datetime.datetime | None):
        org_id (UUID):
        server_id (UUID):
        server_label (str):
    """

    id: UUID
    period: str
    tb: int
    unit_price_minor: int
    net_minor: int
    currency: str
    status: AdminComputeTrafficPackStatus
    order_id: None | UUID
    created_at: datetime.datetime
    activated_at: datetime.datetime | None
    org_id: UUID
    server_id: UUID
    server_label: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        period = self.period

        tb = self.tb

        unit_price_minor = self.unit_price_minor

        net_minor = self.net_minor

        currency = self.currency

        status = self.status.value

        order_id: None | str
        if isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        created_at = self.created_at.isoformat()

        activated_at: None | str
        if isinstance(self.activated_at, datetime.datetime):
            activated_at = self.activated_at.isoformat()
        else:
            activated_at = self.activated_at

        org_id = str(self.org_id)

        server_id = str(self.server_id)

        server_label = self.server_label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "period": period,
                "tb": tb,
                "unit_price_minor": unit_price_minor,
                "net_minor": net_minor,
                "currency": currency,
                "status": status,
                "order_id": order_id,
                "created_at": created_at,
                "activated_at": activated_at,
                "org_id": org_id,
                "server_id": server_id,
                "server_label": server_label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        period = d.pop("period")

        tb = d.pop("tb")

        unit_price_minor = d.pop("unit_price_minor")

        net_minor = d.pop("net_minor")

        currency = d.pop("currency")

        status = AdminComputeTrafficPackStatus(d.pop("status"))

        def _parse_order_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_id_type_0 = UUID(data)

                return order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        order_id = _parse_order_id(d.pop("order_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_activated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                activated_at_type_0 = datetime.datetime.fromisoformat(data)

                return activated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        activated_at = _parse_activated_at(d.pop("activated_at"))

        org_id = UUID(d.pop("org_id"))

        server_id = UUID(d.pop("server_id"))

        server_label = d.pop("server_label")

        admin_compute_traffic_pack = cls(
            id=id,
            period=period,
            tb=tb,
            unit_price_minor=unit_price_minor,
            net_minor=net_minor,
            currency=currency,
            status=status,
            order_id=order_id,
            created_at=created_at,
            activated_at=activated_at,
            org_id=org_id,
            server_id=server_id,
            server_label=server_label,
        )

        return admin_compute_traffic_pack
