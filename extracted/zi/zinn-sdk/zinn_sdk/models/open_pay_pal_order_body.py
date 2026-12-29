from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.open_pay_pal_order_body_rail import OpenPayPalOrderBodyRail
from ..types import UNSET, Unset

T = TypeVar("T", bound="OpenPayPalOrderBody")


@_attrs_define
class OpenPayPalOrderBody:
    """
    Attributes:
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        rail (OpenPayPalOrderBodyRail | Unset): `card` for PayPal's Advanced card fields (3-D Secure when required);
            `wallet` (or absent) for the PayPal Buttons. Default: OpenPayPalOrderBodyRail.WALLET.
    """

    accept_refund_terms: bool | Unset = UNSET
    rail: OpenPayPalOrderBodyRail | Unset = OpenPayPalOrderBodyRail.WALLET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accept_refund_terms = self.accept_refund_terms

        rail: str | Unset = UNSET
        if not isinstance(self.rail, Unset):
            rail = self.rail.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if rail is not UNSET:
            field_dict["rail"] = rail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        _rail = d.pop("rail", UNSET)
        rail: OpenPayPalOrderBodyRail | Unset
        if isinstance(_rail, Unset):
            rail = UNSET
        else:
            rail = OpenPayPalOrderBodyRail(_rail)

        open_pay_pal_order_body = cls(
            accept_refund_terms=accept_refund_terms,
            rail=rail,
        )

        open_pay_pal_order_body.additional_properties = d
        return open_pay_pal_order_body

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
