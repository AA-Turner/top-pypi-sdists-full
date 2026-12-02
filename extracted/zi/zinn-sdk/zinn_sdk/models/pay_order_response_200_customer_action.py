from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PayOrderResponse200CustomerAction")


@_attrs_define
class PayOrderResponse200CustomerAction:
    """Present only when the attempt needs the customer to finish it in a browser (PayPal approval, a crypto invoice, a 3-D
    Secure step). Short-lived and never stored — request it again rather than keeping it.

        Attributes:
            kind (str):  Example: approve.
            url (str):
    """

    kind: str
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        url = d.pop("url")

        pay_order_response_200_customer_action = cls(
            kind=kind,
            url=url,
        )

        pay_order_response_200_customer_action.additional_properties = d
        return pay_order_response_200_customer_action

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
