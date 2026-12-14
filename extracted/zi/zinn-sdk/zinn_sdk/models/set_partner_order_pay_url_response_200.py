from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SetPartnerOrderPayUrlResponse200")


@_attrs_define
class SetPartnerOrderPayUrlResponse200:
    """
    Attributes:
        order_id (UUID):
        pay_url (str): The stored page, or `""` when none is set.
    """

    order_id: UUID
    pay_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        pay_url = self.pay_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "pay_url": pay_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        pay_url = d.pop("pay_url")

        set_partner_order_pay_url_response_200 = cls(
            order_id=order_id,
            pay_url=pay_url,
        )

        set_partner_order_pay_url_response_200.additional_properties = d
        return set_partner_order_pay_url_response_200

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
