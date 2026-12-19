from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerExtraPriceListGroups")


@_attrs_define
class ResellerExtraPriceListGroups:
    """
    Attributes:
        seo_data (bool):
        seo_services (bool):
    """

    seo_data: bool
    seo_services: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seo_data = self.seo_data

        seo_services = self.seo_services

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "seo_data": seo_data,
                "seo_services": seo_services,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seo_data = d.pop("seo_data")

        seo_services = d.pop("seo_services")

        reseller_extra_price_list_groups = cls(
            seo_data=seo_data,
            seo_services=seo_services,
        )

        reseller_extra_price_list_groups.additional_properties = d
        return reseller_extra_price_list_groups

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
