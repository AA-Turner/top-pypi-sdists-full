from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.vendor_balance import VendorBalance


T = TypeVar("T", bound="VendorBalanceList")


@_attrs_define
class VendorBalanceList:
    """Every funding account, with whether the figures came from cache.

    Attributes:
        data (list[VendorBalance]): One row per funding account.
        cached (bool): Whether this reading came from the shared cache rather than a live vendor call. Surfaced so
            "cached" is never mistaken for "current". Example: True.
        ttl_seconds (int): How long a cached reading is held. Example: 300.
    """

    data: list[VendorBalance]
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
        from ..models.vendor_balance import VendorBalance  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = VendorBalance.from_dict(data_item_data)

            data.append(data_item)

        cached = d.pop("cached")

        ttl_seconds = d.pop("ttl_seconds")

        vendor_balance_list = cls(
            data=data,
            cached=cached,
            ttl_seconds=ttl_seconds,
        )

        return vendor_balance_list
