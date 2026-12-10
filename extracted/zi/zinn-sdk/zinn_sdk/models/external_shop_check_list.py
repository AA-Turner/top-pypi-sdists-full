from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.external_shop_check import ExternalShopCheck


T = TypeVar("T", bound="ExternalShopCheckList")


@_attrs_define
class ExternalShopCheckList:
    """
    Attributes:
        slots (int): Shops the organisation has paid to have checked.
        price_usd_minor (int): Price per shop per month, USD minor units.
        shop_kinds (list[str]):
        items (list[ExternalShopCheck]):
    """

    slots: int
    price_usd_minor: int
    shop_kinds: list[str]
    items: list[ExternalShopCheck]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slots = self.slots

        price_usd_minor = self.price_usd_minor

        shop_kinds = self.shop_kinds

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slots": slots,
                "price_usd_minor": price_usd_minor,
                "shop_kinds": shop_kinds,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.external_shop_check import ExternalShopCheck  # noqa: PLC0415

        d = dict(src_dict)
        slots = d.pop("slots")

        price_usd_minor = d.pop("price_usd_minor")

        shop_kinds = cast(list[str], d.pop("shop_kinds"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ExternalShopCheck.from_dict(items_item_data)

            items.append(items_item)

        external_shop_check_list = cls(
            slots=slots,
            price_usd_minor=price_usd_minor,
            shop_kinds=shop_kinds,
            items=items,
        )

        external_shop_check_list.additional_properties = d
        return external_shop_check_list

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
