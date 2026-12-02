from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.vendor_spend import VendorSpend


T = TypeVar("T", bound="VendorSpendList")


@_attrs_define
class VendorSpendList:
    """
    Attributes:
        data (list[VendorSpend]):
        cached (bool): Whether this reading came from the shared cache.
        ttl_seconds (int):  Example: 900.
    """

    data: list[VendorSpend]
    cached: bool
    ttl_seconds: int

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        cached = self.cached

        ttl_seconds = self.ttl_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "cached": cached,
                "ttl_seconds": ttl_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_spend import VendorSpend  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = VendorSpend.from_dict(data_item_data)

            data.append(data_item)

        cached = d.pop("cached")

        ttl_seconds = d.pop("ttl_seconds")

        vendor_spend_list = cls(
            data=data,
            cached=cached,
            ttl_seconds=ttl_seconds,
        )

        return vendor_spend_list
