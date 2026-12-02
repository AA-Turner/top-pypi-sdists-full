from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoDataOverviewKeysItem")


@_attrs_define
class SeoDataOverviewKeysItem:
    """
    Attributes:
        vendor (str):
        status (str):
        key_hint (str):
    """

    vendor: str
    status: str
    key_hint: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        status = self.status

        key_hint = self.key_hint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "status": status,
                "key_hint": key_hint,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor = d.pop("vendor")

        status = d.pop("status")

        key_hint = d.pop("key_hint")

        seo_data_overview_keys_item = cls(
            vendor=vendor,
            status=status,
            key_hint=key_hint,
        )

        seo_data_overview_keys_item.additional_properties = d
        return seo_data_overview_keys_item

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
