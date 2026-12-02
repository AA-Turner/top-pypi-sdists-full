from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_catalogue_offers_item_products_item_audience import (
    SeoOfferCatalogueOffersItemProductsItemAudience,
)
from ..models.seo_offer_catalogue_offers_item_products_item_kind import SeoOfferCatalogueOffersItemProductsItemKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_offer_catalogue_offers_item_products_item_facts import (
        SeoOfferCatalogueOffersItemProductsItemFacts,
    )


T = TypeVar("T", bound="SeoOfferCatalogueOffersItemProductsItem")


@_attrs_define
class SeoOfferCatalogueOffersItemProductsItem:
    """
    Attributes:
        key (str):
        kind (SeoOfferCatalogueOffersItemProductsItemKind):
        available (bool):
        audience (SeoOfferCatalogueOffersItemProductsItemAudience | Unset): zs-658: shown only to a site hosted with us,
            or only to one hosted elsewhere (the list a site receives is already filtered).
        facts (SeoOfferCatalogueOffersItemProductsItemFacts | Unset): Read from the live row: `price_minor` and
            `interval` (extra, plan, domain, bundle with `list_minor`, `saving_minor`, `parts`), or `from_minor` and
            `listings` (market, aged), or `path` and `terms` (account), or for `cdn` `price_minor` (the monthly minimum),
            `per_gb_micros`, `monthly_minimum_micros` and `screen`, or `unit_micros`, `monthly_micros` and `path` (credits —
            a tool paid per use from Zinn® credits, priced from its live per-unit row in USD micros). Integer minor units of
            `currency` unless named micros.
    """

    key: str
    kind: SeoOfferCatalogueOffersItemProductsItemKind
    available: bool
    audience: SeoOfferCatalogueOffersItemProductsItemAudience | Unset = UNSET
    facts: SeoOfferCatalogueOffersItemProductsItemFacts | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        kind = self.kind.value

        available = self.available

        audience: str | Unset = UNSET
        if not isinstance(self.audience, Unset):
            audience = self.audience.value

        facts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.facts, Unset):
            facts = self.facts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "kind": kind,
                "available": available,
            }
        )
        if audience is not UNSET:
            field_dict["audience"] = audience
        if facts is not UNSET:
            field_dict["facts"] = facts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_catalogue_offers_item_products_item_facts import (
            SeoOfferCatalogueOffersItemProductsItemFacts,  # noqa: PLC0415
        )

        d = dict(src_dict)
        key = d.pop("key")

        kind = SeoOfferCatalogueOffersItemProductsItemKind(d.pop("kind"))

        available = d.pop("available")

        _audience = d.pop("audience", UNSET)
        audience: SeoOfferCatalogueOffersItemProductsItemAudience | Unset
        if isinstance(_audience, Unset):
            audience = UNSET
        else:
            audience = SeoOfferCatalogueOffersItemProductsItemAudience(_audience)

        _facts = d.pop("facts", UNSET)
        facts: SeoOfferCatalogueOffersItemProductsItemFacts | Unset
        if isinstance(_facts, Unset):
            facts = UNSET
        else:
            facts = SeoOfferCatalogueOffersItemProductsItemFacts.from_dict(_facts)

        seo_offer_catalogue_offers_item_products_item = cls(
            key=key,
            kind=kind,
            available=available,
            audience=audience,
            facts=facts,
        )

        seo_offer_catalogue_offers_item_products_item.additional_properties = d
        return seo_offer_catalogue_offers_item_products_item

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
