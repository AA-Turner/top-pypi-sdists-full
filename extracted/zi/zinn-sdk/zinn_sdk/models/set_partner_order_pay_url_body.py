from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetPartnerOrderPayUrlBody")


@_attrs_define
class SetPartnerOrderPayUrlBody:
    """
    Attributes:
        pay_url (str): Your page for paying this order, or `""` to clear it.
    """

    pay_url: str

    def to_dict(self) -> dict[str, Any]:
        pay_url = self.pay_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pay_url": pay_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pay_url = d.pop("pay_url")

        set_partner_order_pay_url_body = cls(
            pay_url=pay_url,
        )

        return set_partner_order_pay_url_body
