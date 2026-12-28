from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_decline_class import PaymentDeclineClass

T = TypeVar("T", bound="PaymentFailure")


@_attrs_define
class PaymentFailure:
    """Why the latest payment attempt on an UNPAID order failed, so every surface that shows the order can say what
    happened and what to do (row 1108#29).

        Attributes:
            decline_class (PaymentDeclineClass): Why a payment did not go through, named for what the customer can do about
                it (`engine.commerce.payment_help.NoticeClass`). `processing`: our side or the gateway's, not the customer's
                card. `unknown`: not positively identified, so nothing is guessed. `card_postcode`: the billing postcode did not
                match the one the card's bank holds. `other_method`: this card will not go through; another card or way to pay
                can.
            rail (str): The payment rail of the failed attempt (`stripe`, `paypal`, `nowpayments`, …).
            failed_at (datetime.datetime):
    """

    decline_class: PaymentDeclineClass
    rail: str
    failed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        decline_class = self.decline_class.value

        rail = self.rail

        failed_at = self.failed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "decline_class": decline_class,
                "rail": rail,
                "failed_at": failed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        decline_class = PaymentDeclineClass(d.pop("decline_class"))

        rail = d.pop("rail")

        failed_at = datetime.datetime.fromisoformat(d.pop("failed_at"))

        payment_failure = cls(
            decline_class=decline_class,
            rail=rail,
            failed_at=failed_at,
        )

        payment_failure.additional_properties = d
        return payment_failure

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
