from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartPartnerPaymentBody")


@_attrs_define
class StartPartnerPaymentBody:
    """
    Attributes:
        rail (str | Unset): The rail the payer chose, from the `rails` the GET offered. Omitted means the default. A
            rail this order cannot settle on is refused with a sentence — it is never silently replaced by a card form.
            `paypal_card` (M08) is card through PayPal, offered whenever `paypal` is (a `card` order, 3-D Secure when the
            issuer asks).
        setup_intent_id (str | Unset):
        paypal_order_id (str | Unset):
    """

    rail: str | Unset = UNSET
    setup_intent_id: str | Unset = UNSET
    paypal_order_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rail = self.rail

        setup_intent_id = self.setup_intent_id

        paypal_order_id = self.paypal_order_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if rail is not UNSET:
            field_dict["rail"] = rail
        if setup_intent_id is not UNSET:
            field_dict["setup_intent_id"] = setup_intent_id
        if paypal_order_id is not UNSET:
            field_dict["paypal_order_id"] = paypal_order_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rail = d.pop("rail", UNSET)

        setup_intent_id = d.pop("setup_intent_id", UNSET)

        paypal_order_id = d.pop("paypal_order_id", UNSET)

        start_partner_payment_body = cls(
            rail=rail,
            setup_intent_id=setup_intent_id,
            paypal_order_id=paypal_order_id,
        )

        start_partner_payment_body.additional_properties = d
        return start_partner_payment_body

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
