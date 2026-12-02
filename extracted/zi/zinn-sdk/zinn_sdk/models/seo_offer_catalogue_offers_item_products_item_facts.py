from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoOfferCatalogueOffersItemProductsItemFacts")


@_attrs_define
class SeoOfferCatalogueOffersItemProductsItemFacts:
    """Read from the live row: `price_minor` and `interval` (extra, plan, domain, bundle with `list_minor`, `saving_minor`,
    `parts`), or `from_minor` and `listings` (market, aged), or `path` and `terms` (account), or for `cdn` `price_minor`
    (the monthly minimum), `per_gb_micros`, `monthly_minimum_micros` and `screen`, or `unit_micros`, `monthly_micros`
    and `path` (credits — a tool paid per use from Zinn® credits, priced from its live per-unit row in USD micros).
    Integer minor units of `currency` unless named micros.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seo_offer_catalogue_offers_item_products_item_facts = cls()

        seo_offer_catalogue_offers_item_products_item_facts.additional_properties = d
        return seo_offer_catalogue_offers_item_products_item_facts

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
