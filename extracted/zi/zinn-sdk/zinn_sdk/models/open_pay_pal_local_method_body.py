from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.open_pay_pal_local_method_body_method import OpenPayPalLocalMethodBodyMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="OpenPayPalLocalMethodBody")


@_attrs_define
class OpenPayPalLocalMethodBody:
    """
    Attributes:
        method (OpenPayPalLocalMethodBodyMethod):
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
    """

    method: OpenPayPalLocalMethodBodyMethod
    accept_refund_terms: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        method = self.method.value

        accept_refund_terms = self.accept_refund_terms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "method": method,
            }
        )
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        method = OpenPayPalLocalMethodBodyMethod(d.pop("method"))

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        open_pay_pal_local_method_body = cls(
            method=method,
            accept_refund_terms=accept_refund_terms,
        )

        open_pay_pal_local_method_body.additional_properties = d
        return open_pay_pal_local_method_body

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
