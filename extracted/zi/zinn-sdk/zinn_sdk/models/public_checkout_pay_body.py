from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicCheckoutPayBody")


@_attrs_define
class PublicCheckoutPayBody:
    """
    Attributes:
        status_token (str):
        locale (str | Unset): The language `reason_message` is written in (default `en`).
        rail (str | Unset): The rail the payer chose, from the `rails` the summary offered. A rail this order cannot
            settle on is refused, never replaced by a card form. `paypal_card` (M08) is card through PayPal: offered
            whenever `paypal` is, it opens PayPal's card-form order (3-D Secure when the issuer asks), always one-time.
        setup_intent_id (str | Unset):
        paypal_order_id (str | Unset):
        save_card (bool | Unset):  Default: True.
        renew_automatically (bool | None | Unset):
        local_method (str | Unset): PAYPALCARDS r13. With `rail: paypal`, a bank method from the summary's
            `local_methods`; opens that bank's page (`redirect_url`). A method the order does not offer is refused (409).
    """

    status_token: str
    locale: str | Unset = UNSET
    rail: str | Unset = UNSET
    setup_intent_id: str | Unset = UNSET
    paypal_order_id: str | Unset = UNSET
    save_card: bool | Unset = True
    renew_automatically: bool | None | Unset = UNSET
    local_method: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status_token = self.status_token

        locale = self.locale

        rail = self.rail

        setup_intent_id = self.setup_intent_id

        paypal_order_id = self.paypal_order_id

        save_card = self.save_card

        renew_automatically: bool | None | Unset
        if isinstance(self.renew_automatically, Unset):
            renew_automatically = UNSET
        else:
            renew_automatically = self.renew_automatically

        local_method = self.local_method

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status_token": status_token,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if rail is not UNSET:
            field_dict["rail"] = rail
        if setup_intent_id is not UNSET:
            field_dict["setup_intent_id"] = setup_intent_id
        if paypal_order_id is not UNSET:
            field_dict["paypal_order_id"] = paypal_order_id
        if save_card is not UNSET:
            field_dict["save_card"] = save_card
        if renew_automatically is not UNSET:
            field_dict["renew_automatically"] = renew_automatically
        if local_method is not UNSET:
            field_dict["local_method"] = local_method

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status_token = d.pop("status_token")

        locale = d.pop("locale", UNSET)

        rail = d.pop("rail", UNSET)

        setup_intent_id = d.pop("setup_intent_id", UNSET)

        paypal_order_id = d.pop("paypal_order_id", UNSET)

        save_card = d.pop("save_card", UNSET)

        def _parse_renew_automatically(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        renew_automatically = _parse_renew_automatically(d.pop("renew_automatically", UNSET))

        local_method = d.pop("local_method", UNSET)

        public_checkout_pay_body = cls(
            status_token=status_token,
            locale=locale,
            rail=rail,
            setup_intent_id=setup_intent_id,
            paypal_order_id=paypal_order_id,
            save_card=save_card,
            renew_automatically=renew_automatically,
            local_method=local_method,
        )

        public_checkout_pay_body.additional_properties = d
        return public_checkout_pay_body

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
