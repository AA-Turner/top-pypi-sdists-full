from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_edge_vendor_category import ResellerEdgeVendorCategory
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerEdgeVendor")


@_attrs_define
class ResellerEdgeVendor:
    """
    Attributes:
        category (ResellerEdgeVendorCategory): Which kind of network this is.
        vendor (str): The network's key, as used when creating a site (`cloudflare`, …).
        label (str): The network's display name. Never show `vendor` to a customer.
        enabled (bool): Whether your clients may be placed on it. A network you have never touched is `true` — these
            switches record exceptions, not a full list.
        inherited_off (bool | Unset): Only on the per-client view. `true` means you have turned this network off for
            **all** your clients, so it cannot be turned back on for this one here.
    """

    category: ResellerEdgeVendorCategory
    vendor: str
    label: str
    enabled: bool
    inherited_off: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        vendor = self.vendor

        label = self.label

        enabled = self.enabled

        inherited_off = self.inherited_off

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "vendor": vendor,
                "label": label,
                "enabled": enabled,
            }
        )
        if inherited_off is not UNSET:
            field_dict["inherited_off"] = inherited_off

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = ResellerEdgeVendorCategory(d.pop("category"))

        vendor = d.pop("vendor")

        label = d.pop("label")

        enabled = d.pop("enabled")

        inherited_off = d.pop("inherited_off", UNSET)

        reseller_edge_vendor = cls(
            category=category,
            vendor=vendor,
            label=label,
            enabled=enabled,
            inherited_off=inherited_off,
        )

        reseller_edge_vendor.additional_properties = d
        return reseller_edge_vendor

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
