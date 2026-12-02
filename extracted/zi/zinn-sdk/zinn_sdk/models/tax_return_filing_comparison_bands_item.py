from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxReturnFilingComparisonBandsItem")


@_attrs_define
class TaxReturnFilingComparisonBandsItem:
    """
    Attributes:
        country (str):
        rate_bps (int):
        filed_net_minor (int):
        filed_vat_minor (int):
        current_net_minor (int):
        current_vat_minor (int):
        net_delta_minor (int | Unset):
        vat_delta_minor (int | Unset):
    """

    country: str
    rate_bps: int
    filed_net_minor: int
    filed_vat_minor: int
    current_net_minor: int
    current_vat_minor: int
    net_delta_minor: int | Unset = UNSET
    vat_delta_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        rate_bps = self.rate_bps

        filed_net_minor = self.filed_net_minor

        filed_vat_minor = self.filed_vat_minor

        current_net_minor = self.current_net_minor

        current_vat_minor = self.current_vat_minor

        net_delta_minor = self.net_delta_minor

        vat_delta_minor = self.vat_delta_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "rate_bps": rate_bps,
                "filed_net_minor": filed_net_minor,
                "filed_vat_minor": filed_vat_minor,
                "current_net_minor": current_net_minor,
                "current_vat_minor": current_vat_minor,
            }
        )
        if net_delta_minor is not UNSET:
            field_dict["net_delta_minor"] = net_delta_minor
        if vat_delta_minor is not UNSET:
            field_dict["vat_delta_minor"] = vat_delta_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        rate_bps = d.pop("rate_bps")

        filed_net_minor = d.pop("filed_net_minor")

        filed_vat_minor = d.pop("filed_vat_minor")

        current_net_minor = d.pop("current_net_minor")

        current_vat_minor = d.pop("current_vat_minor")

        net_delta_minor = d.pop("net_delta_minor", UNSET)

        vat_delta_minor = d.pop("vat_delta_minor", UNSET)

        tax_return_filing_comparison_bands_item = cls(
            country=country,
            rate_bps=rate_bps,
            filed_net_minor=filed_net_minor,
            filed_vat_minor=filed_vat_minor,
            current_net_minor=current_net_minor,
            current_vat_minor=current_vat_minor,
            net_delta_minor=net_delta_minor,
            vat_delta_minor=vat_delta_minor,
        )

        tax_return_filing_comparison_bands_item.additional_properties = d
        return tax_return_filing_comparison_bands_item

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
