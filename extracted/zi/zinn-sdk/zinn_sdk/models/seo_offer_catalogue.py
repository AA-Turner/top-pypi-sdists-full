from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_catalogue_currency import SeoOfferCatalogueCurrency

if TYPE_CHECKING:
    from ..models.seo_offer_catalogue_offers_item import SeoOfferCatalogueOffersItem


T = TypeVar("T", bound="SeoOfferCatalogue")


@_attrs_define
class SeoOfferCatalogue:
    """
    Attributes:
        currency (SeoOfferCatalogueCurrency):
        dashboard (str): The dashboard address orders continue on.
        offers (list[SeoOfferCatalogueOffersItem]):
    """

    currency: SeoOfferCatalogueCurrency
    dashboard: str
    offers: list[SeoOfferCatalogueOffersItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency.value

        dashboard = self.dashboard

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "dashboard": dashboard,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_catalogue_offers_item import SeoOfferCatalogueOffersItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = SeoOfferCatalogueCurrency(d.pop("currency"))

        dashboard = d.pop("dashboard")

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SeoOfferCatalogueOffersItem.from_dict(offers_item_data)

            offers.append(offers_item)

        seo_offer_catalogue = cls(
            currency=currency,
            dashboard=dashboard,
            offers=offers,
        )

        seo_offer_catalogue.additional_properties = d
        return seo_offer_catalogue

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
