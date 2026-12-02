from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RenewNowOrder")


@_attrs_define
class RenewNowOrder:
    """The ONE **unpaid** order that renews a subscription (`POST /v1/subscriptions/{subscriptionId}/renew-now`). ⛔⛔ No
    money has been taken; settle it through `POST /v1/orders/{orderId}/pay`.

        Attributes:
            order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            order_number (str):
            periods (int):
            total_amount_minor (int): Including tax, server-computed.
            currency (str):
            status (str):
            reused (bool): True when this order already existed.
    """

    order_id: UUID
    order_number: str
    periods: int
    total_amount_minor: int
    currency: str
    status: str
    reused: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        order_number = self.order_number

        periods = self.periods

        total_amount_minor = self.total_amount_minor

        currency = self.currency

        status = self.status

        reused = self.reused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "order_number": order_number,
                "periods": periods,
                "total_amount_minor": total_amount_minor,
                "currency": currency,
                "status": status,
                "reused": reused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        order_number = d.pop("order_number")

        periods = d.pop("periods")

        total_amount_minor = d.pop("total_amount_minor")

        currency = d.pop("currency")

        status = d.pop("status")

        reused = d.pop("reused")

        renew_now_order = cls(
            order_id=order_id,
            order_number=order_number,
            periods=periods,
            total_amount_minor=total_amount_minor,
            currency=currency,
            status=status,
            reused=reused,
        )

        renew_now_order.additional_properties = d
        return renew_now_order

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
