from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.staff_platform_transfer_supplier_prices_item_components import (
        StaffPlatformTransferSupplierPricesItemComponents,
    )


T = TypeVar("T", bound="StaffPlatformTransferSupplierPricesItem")


@_attrs_define
class StaffPlatformTransferSupplierPricesItem:
    """
    Attributes:
        vendor_code (str):
        cost_usd_minor (int):
        source_url (str):
        read_at (datetime.datetime):
        components (StaffPlatformTransferSupplierPricesItemComponents | Unset):
    """

    vendor_code: str
    cost_usd_minor: int
    source_url: str
    read_at: datetime.datetime
    components: StaffPlatformTransferSupplierPricesItemComponents | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor_code = self.vendor_code

        cost_usd_minor = self.cost_usd_minor

        source_url = self.source_url

        read_at = self.read_at.isoformat()

        components: dict[str, Any] | Unset = UNSET
        if not isinstance(self.components, Unset):
            components = self.components.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor_code": vendor_code,
                "cost_usd_minor": cost_usd_minor,
                "source_url": source_url,
                "read_at": read_at,
            }
        )
        if components is not UNSET:
            field_dict["components"] = components

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.staff_platform_transfer_supplier_prices_item_components import (
            StaffPlatformTransferSupplierPricesItemComponents,  # noqa: PLC0415
        )

        d = dict(src_dict)
        vendor_code = d.pop("vendor_code")

        cost_usd_minor = d.pop("cost_usd_minor")

        source_url = d.pop("source_url")

        read_at = datetime.datetime.fromisoformat(d.pop("read_at"))

        _components = d.pop("components", UNSET)
        components: StaffPlatformTransferSupplierPricesItemComponents | Unset
        if isinstance(_components, Unset):
            components = UNSET
        else:
            components = StaffPlatformTransferSupplierPricesItemComponents.from_dict(_components)

        staff_platform_transfer_supplier_prices_item = cls(
            vendor_code=vendor_code,
            cost_usd_minor=cost_usd_minor,
            source_url=source_url,
            read_at=read_at,
            components=components,
        )

        staff_platform_transfer_supplier_prices_item.additional_properties = d
        return staff_platform_transfer_supplier_prices_item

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
