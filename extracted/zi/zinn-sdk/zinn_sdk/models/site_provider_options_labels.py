from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteProviderOptionsLabels")


@_attrs_define
class SiteProviderOptionsLabels:
    """P6e-057. `vendor -> customer-facing name` for every CDN and DNS network this answer names (`cdn.vendors`, the DNS
    pool, `dns.paid`, `dns.registrar_scoped`), from the platform's one name map, so the wizard names a network exactly
    as the CDN tab, the move targets and the connect form do. DNS networks carry their real name.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_provider_options_labels = cls()

        site_provider_options_labels.additional_properties = d
        return site_provider_options_labels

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
