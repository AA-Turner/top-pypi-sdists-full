from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AddExternalShopCheckoutCheckBody")


@_attrs_define
class AddExternalShopCheckoutCheckBody:
    """
    Attributes:
        host (str): The shop's host name, for example shop.example.com.
        shop_kind (str): One of `shop_kinds` from the list.
    """

    host: str
    shop_kind: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        shop_kind = self.shop_kind

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "shop_kind": shop_kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        shop_kind = d.pop("shop_kind")

        add_external_shop_checkout_check_body = cls(
            host=host,
            shop_kind=shop_kind,
        )

        add_external_shop_checkout_check_body.additional_properties = d
        return add_external_shop_checkout_check_body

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
