from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_vendor_link_guarantee_options_item import MarketplaceVendorLinkGuaranteeOptionsItem


T = TypeVar("T", bound="MarketplaceVendorLinkGuarantee")


@_attrs_define
class MarketplaceVendorLinkGuarantee:
    """
    Attributes:
        term (str): Stored term, blank when none is set.
        effective (str): The term buyers see.
        default (str):
        options (list[MarketplaceVendorLinkGuaranteeOptionsItem]):
    """

    term: str
    effective: str
    default: str
    options: list[MarketplaceVendorLinkGuaranteeOptionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term

        effective = self.effective

        default = self.default

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term": term,
                "effective": effective,
                "default": default,
                "options": options,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_vendor_link_guarantee_options_item import MarketplaceVendorLinkGuaranteeOptionsItem  # noqa: PLC0415

        d = dict(src_dict)
        term = d.pop("term")

        effective = d.pop("effective")

        default = d.pop("default")

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = MarketplaceVendorLinkGuaranteeOptionsItem.from_dict(options_item_data)

            options.append(options_item)

        marketplace_vendor_link_guarantee = cls(
            term=term,
            effective=effective,
            default=default,
            options=options,
        )

        marketplace_vendor_link_guarantee.additional_properties = d
        return marketplace_vendor_link_guarantee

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
