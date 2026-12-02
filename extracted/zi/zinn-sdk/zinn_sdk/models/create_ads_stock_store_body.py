from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsStockStoreBody")


@_attrs_define
class CreateAdsStockStoreBody:
    """
    Attributes:
        store_url (str):
        label (str | Unset):
    """

    store_url: str
    label: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        store_url = self.store_url

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "store_url": store_url,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        store_url = d.pop("store_url")

        label = d.pop("label", UNSET)

        create_ads_stock_store_body = cls(
            store_url=store_url,
            label=label,
        )

        return create_ads_stock_store_body
