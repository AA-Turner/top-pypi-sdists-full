from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.reseller_edge_vendor_ref_category import ResellerEdgeVendorRefCategory

T = TypeVar("T", bound="ResellerEdgeVendorRef")


@_attrs_define
class ResellerEdgeVendorRef:
    """
    Attributes:
        category (ResellerEdgeVendorRefCategory):
        vendor (str):
    """

    category: ResellerEdgeVendorRefCategory
    vendor: str

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        vendor = self.vendor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "category": category,
                "vendor": vendor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = ResellerEdgeVendorRefCategory(d.pop("category"))

        vendor = d.pop("vendor")

        reseller_edge_vendor_ref = cls(
            category=category,
            vendor=vendor,
        )

        return reseller_edge_vendor_ref
