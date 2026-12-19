from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_extra_price_item import ResellerExtraPriceItem
    from ..models.reseller_extra_price_list_groups import ResellerExtraPriceListGroups


T = TypeVar("T", bound="ResellerExtraPriceList")


@_attrs_define
class ResellerExtraPriceList:
    """
    Attributes:
        currency (str):
        groups (ResellerExtraPriceListGroups):
        items (list[ResellerExtraPriceItem]):
    """

    currency: str
    groups: ResellerExtraPriceListGroups
    items: list[ResellerExtraPriceItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        groups = self.groups.to_dict()

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "groups": groups,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_extra_price_item import ResellerExtraPriceItem  # noqa: PLC0415
        from ..models.reseller_extra_price_list_groups import ResellerExtraPriceListGroups  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        groups = ResellerExtraPriceListGroups.from_dict(d.pop("groups"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ResellerExtraPriceItem.from_dict(items_item_data)

            items.append(items_item)

        reseller_extra_price_list = cls(
            currency=currency,
            groups=groups,
            items=items,
        )

        reseller_extra_price_list.additional_properties = d
        return reseller_extra_price_list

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
