from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="XeroSettingsSuggestedVatRegisteredMap")


@_attrs_define
class XeroSettingsSuggestedVatRegisteredMap:
    """Read-only guidance, not a setting: the Xero rate names to use once registered, so the operator editing the map is
    not guessing. `outside_scope` stays `No VAT` — it is not zero-rated, and coding it so would put it in the return's
    turnover boxes.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        xero_settings_suggested_vat_registered_map = cls()

        xero_settings_suggested_vat_registered_map.additional_properties = d
        return xero_settings_suggested_vat_registered_map

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
