from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.zinn_cdn_price import ZinnCdnPrice
    from ..models.zinn_cdn_zone import ZinnCdnZone


T = TypeVar("T", bound="ZinnCdnZoneList")


@_attrs_define
class ZinnCdnZoneList:
    """
    Attributes:
        data (list[ZinnCdnZone]):
        price (ZinnCdnPrice):
    """

    data: list[ZinnCdnZone]
    price: ZinnCdnPrice
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        price = self.price.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "price": price,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_cdn_price import ZinnCdnPrice  # noqa: PLC0415
        from ..models.zinn_cdn_zone import ZinnCdnZone  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ZinnCdnZone.from_dict(data_item_data)

            data.append(data_item)

        price = ZinnCdnPrice.from_dict(d.pop("price"))

        zinn_cdn_zone_list = cls(
            data=data,
            price=price,
        )

        zinn_cdn_zone_list.additional_properties = d
        return zinn_cdn_zone_list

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
