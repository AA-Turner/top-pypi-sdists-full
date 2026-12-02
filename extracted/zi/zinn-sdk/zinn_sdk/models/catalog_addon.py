from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.catalog_addon_fulfilment import CatalogAddonFulfilment
from ..models.catalog_addon_interval import CatalogAddonInterval

if TYPE_CHECKING:
    from ..models.catalog_addon_price import CatalogAddonPrice


T = TypeVar("T", bound="CatalogAddon")


@_attrs_define
class CatalogAddon:
    """
    Attributes:
        code (str):
        name (str):
        summary (str):
        category (str):
        interval (CatalogAddonInterval):
        fulfilment (CatalogAddonFulfilment):
        product_lines (list[str]): The product-line codes it is sold on; empty (with `all_lines: true`) means every
            line. When `excluded_product_lines` is non-empty this is the explicit list of lines it IS sold on, and
            `all_lines` is `false`.
        all_lines (bool):
        excluded_product_lines (list[str]): The product lines it is NOT sold on. A hosting or add-on order naming the
            add-on on one of these lines is refused with `addon_not_offered`. `?product_line=` applies the same rule.
        prices (list[CatalogAddonPrice]):
    """

    code: str
    name: str
    summary: str
    category: str
    interval: CatalogAddonInterval
    fulfilment: CatalogAddonFulfilment
    product_lines: list[str]
    all_lines: bool
    excluded_product_lines: list[str]
    prices: list[CatalogAddonPrice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        summary = self.summary

        category = self.category

        interval = self.interval.value

        fulfilment = self.fulfilment.value

        product_lines = self.product_lines

        all_lines = self.all_lines

        excluded_product_lines = self.excluded_product_lines

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "summary": summary,
                "category": category,
                "interval": interval,
                "fulfilment": fulfilment,
                "product_lines": product_lines,
                "all_lines": all_lines,
                "excluded_product_lines": excluded_product_lines,
                "prices": prices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.catalog_addon_price import CatalogAddonPrice  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        summary = d.pop("summary")

        category = d.pop("category")

        interval = CatalogAddonInterval(d.pop("interval"))

        fulfilment = CatalogAddonFulfilment(d.pop("fulfilment"))

        product_lines = cast(list[str], d.pop("product_lines"))

        all_lines = d.pop("all_lines")

        excluded_product_lines = cast(list[str], d.pop("excluded_product_lines"))

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = CatalogAddonPrice.from_dict(prices_item_data)

            prices.append(prices_item)

        catalog_addon = cls(
            code=code,
            name=name,
            summary=summary,
            category=category,
            interval=interval,
            fulfilment=fulfilment,
            product_lines=product_lines,
            all_lines=all_lines,
            excluded_product_lines=excluded_product_lines,
            prices=prices,
        )

        catalog_addon.additional_properties = d
        return catalog_addon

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
