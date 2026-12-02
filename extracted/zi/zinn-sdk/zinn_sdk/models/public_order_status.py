from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_order_status_state import PublicOrderStatusState

T = TypeVar("T", bound="PublicOrderStatus")


@_attrs_define
class PublicOrderStatus:
    """A guest order's payment state as the buyer must read it (ORDERCONF-1121). No personal data: who placed it is never
    part of the answer.

        Attributes:
            order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            state (PublicOrderStatusState): `paid` — the money is in (paid, being delivered, delivered). `payment_due` —
                nothing has arrived, including a card the bank wants authenticated: pay now (card, PayPal or crypto).
                `processing` — payment is on its way and must NOT be repeated (crypto seen and confirming, a card authorised, a
                PayPal payment approved and not yet settled). `failed` — the payment failed; try again or another method.
                `closed` — canceled (an unpaid order is canceled after 7 days) or refunded.
            currency (str): ISO 4217 code of the order.
            total_minor (int): What the order owes, tax included, in minor units.
            human_ref (str): The order's human reference (`ZD-ORD-…`), the one the receipt e-mail and support use (P1-046).
                It names the order, not who placed it.
    """

    order_id: UUID
    state: PublicOrderStatusState
    currency: str
    total_minor: int
    human_ref: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        state = self.state.value

        currency = self.currency

        total_minor = self.total_minor

        human_ref = self.human_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "state": state,
                "currency": currency,
                "total_minor": total_minor,
                "human_ref": human_ref,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        state = PublicOrderStatusState(d.pop("state"))

        currency = d.pop("currency")

        total_minor = d.pop("total_minor")

        human_ref = d.pop("human_ref")

        public_order_status = cls(
            order_id=order_id,
            state=state,
            currency=currency,
            total_minor=total_minor,
            human_ref=human_ref,
        )

        public_order_status.additional_properties = d
        return public_order_status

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
