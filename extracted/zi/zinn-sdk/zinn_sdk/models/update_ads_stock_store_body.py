from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsStockStoreBody")


@_attrs_define
class UpdateAdsStockStoreBody:
    """
    Attributes:
        enabled (bool | Unset):
        label (str | Unset):
    """

    enabled: bool | Unset = UNSET
    label: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        label = d.pop("label", UNSET)

        update_ads_stock_store_body = cls(
            enabled=enabled,
            label=label,
        )

        return update_ads_stock_store_body
