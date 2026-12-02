from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrderSpecItem")


@_attrs_define
class OrderSpecItem:
    """
    Attributes:
        key (str): The entitlement key (`max_sites`, `disk_gb`, `free_ssl`, …). The **key**, not a sentence: every
            surface renders its own copy in its own language, and both consoles already own an `entitlements.*` catalogue
            for exactly these.
        value (Any): A boolean, an integer or a string depending on which entitlement it is — deliberately untyped on
            the wire for that reason.
    """

    key: str
    value: Any
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        value = d.pop("value")

        order_spec_item = cls(
            key=key,
            value=value,
        )

        order_spec_item.additional_properties = d
        return order_spec_item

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
