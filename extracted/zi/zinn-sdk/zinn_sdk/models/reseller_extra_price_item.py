from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_extra_price_item_group import ResellerExtraPriceItemGroup
from ..models.reseller_extra_price_item_price_source import ResellerExtraPriceItemPriceSource

T = TypeVar("T", bound="ResellerExtraPriceItem")


@_attrs_define
class ResellerExtraPriceItem:
    """One resellable SEO or AI product, priced three ways (integer minor units).

    Attributes:
        code (str):
        name (str):
        category (str):
        group (ResellerExtraPriceItemGroup):
        interval (str):
        currency (str): ISO-4217 code the amounts are in.
        list_price_minor (int): Zinn®'s list price.
        your_cost_minor (int): What you pay us, after your discount.
        your_price_minor (int): What your client pays you.
        price_source (ResellerExtraPriceItemPriceSource):
        margin_minor (int): your_price_minor less your_cost_minor.
        on_sale (bool): Whether the product's group is switched on.
    """

    code: str
    name: str
    category: str
    group: ResellerExtraPriceItemGroup
    interval: str
    currency: str
    list_price_minor: int
    your_cost_minor: int
    your_price_minor: int
    price_source: ResellerExtraPriceItemPriceSource
    margin_minor: int
    on_sale: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        category = self.category

        group = self.group.value

        interval = self.interval

        currency = self.currency

        list_price_minor = self.list_price_minor

        your_cost_minor = self.your_cost_minor

        your_price_minor = self.your_price_minor

        price_source = self.price_source.value

        margin_minor = self.margin_minor

        on_sale = self.on_sale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "category": category,
                "group": group,
                "interval": interval,
                "currency": currency,
                "list_price_minor": list_price_minor,
                "your_cost_minor": your_cost_minor,
                "your_price_minor": your_price_minor,
                "price_source": price_source,
                "margin_minor": margin_minor,
                "on_sale": on_sale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        category = d.pop("category")

        group = ResellerExtraPriceItemGroup(d.pop("group"))

        interval = d.pop("interval")

        currency = d.pop("currency")

        list_price_minor = d.pop("list_price_minor")

        your_cost_minor = d.pop("your_cost_minor")

        your_price_minor = d.pop("your_price_minor")

        price_source = ResellerExtraPriceItemPriceSource(d.pop("price_source"))

        margin_minor = d.pop("margin_minor")

        on_sale = d.pop("on_sale")

        reseller_extra_price_item = cls(
            code=code,
            name=name,
            category=category,
            group=group,
            interval=interval,
            currency=currency,
            list_price_minor=list_price_minor,
            your_cost_minor=your_cost_minor,
            your_price_minor=your_price_minor,
            price_source=price_source,
            margin_minor=margin_minor,
            on_sale=on_sale,
        )

        reseller_extra_price_item.additional_properties = d
        return reseller_extra_price_item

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
