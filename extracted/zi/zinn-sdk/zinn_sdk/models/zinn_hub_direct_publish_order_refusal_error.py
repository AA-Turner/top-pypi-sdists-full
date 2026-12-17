from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_direct_publish_order_refusal_error_code import ZinnHubDirectPublishOrderRefusalErrorCode
from ..models.zinn_hub_direct_publish_order_refusal_error_refused_niches_item import (
    ZinnHubDirectPublishOrderRefusalErrorRefusedNichesItem,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zinn_hub_direct_publish_order_refusal_error_price import ZinnHubDirectPublishOrderRefusalErrorPrice


T = TypeVar("T", bound="ZinnHubDirectPublishOrderRefusalError")


@_attrs_define
class ZinnHubDirectPublishOrderRefusalError:
    """
    Attributes:
        code (ZinnHubDirectPublishOrderRefusalErrorCode):
        message (str):
        refused_niches (list[ZinnHubDirectPublishOrderRefusalErrorRefusedNichesItem] | Unset): With `niche_refused`: the
            order's niches the vendor refuses.
        price (ZinnHubDirectPublishOrderRefusalErrorPrice | Unset):
    """

    code: ZinnHubDirectPublishOrderRefusalErrorCode
    message: str
    refused_niches: list[ZinnHubDirectPublishOrderRefusalErrorRefusedNichesItem] | Unset = UNSET
    price: ZinnHubDirectPublishOrderRefusalErrorPrice | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        refused_niches: list[str] | Unset = UNSET
        if not isinstance(self.refused_niches, Unset):
            refused_niches = []
            for refused_niches_item_data in self.refused_niches:
                refused_niches_item = refused_niches_item_data.value
                refused_niches.append(refused_niches_item)

        price: dict[str, Any] | Unset = UNSET
        if not isinstance(self.price, Unset):
            price = self.price.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "message": message,
            }
        )
        if refused_niches is not UNSET:
            field_dict["refused_niches"] = refused_niches
        if price is not UNSET:
            field_dict["price"] = price

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_hub_direct_publish_order_refusal_error_price import (
            ZinnHubDirectPublishOrderRefusalErrorPrice,  # noqa: PLC0415
        )

        d = dict(src_dict)
        code = ZinnHubDirectPublishOrderRefusalErrorCode(d.pop("code"))

        message = d.pop("message")

        _refused_niches = d.pop("refused_niches", UNSET)
        refused_niches: list[ZinnHubDirectPublishOrderRefusalErrorRefusedNichesItem] | Unset = UNSET
        if _refused_niches is not UNSET:
            refused_niches = []
            for refused_niches_item_data in _refused_niches:
                refused_niches_item = ZinnHubDirectPublishOrderRefusalErrorRefusedNichesItem(refused_niches_item_data)

                refused_niches.append(refused_niches_item)

        _price = d.pop("price", UNSET)
        price: ZinnHubDirectPublishOrderRefusalErrorPrice | Unset
        if isinstance(_price, Unset):
            price = UNSET
        else:
            price = ZinnHubDirectPublishOrderRefusalErrorPrice.from_dict(_price)

        zinn_hub_direct_publish_order_refusal_error = cls(
            code=code,
            message=message,
            refused_niches=refused_niches,
            price=price,
        )

        zinn_hub_direct_publish_order_refusal_error.additional_properties = d
        return zinn_hub_direct_publish_order_refusal_error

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
