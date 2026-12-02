from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_offer_catalogue_offers_item_currency import SeoOfferCatalogueOffersItemCurrency
from ..models.seo_offer_key import SeoOfferKey
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_offer_catalogue_offers_item_products_item import SeoOfferCatalogueOffersItemProductsItem
    from ..models.seo_offer_catalogue_offers_item_referral import SeoOfferCatalogueOffersItemReferral


T = TypeVar("T", bound="SeoOfferCatalogueOffersItem")


@_attrs_define
class SeoOfferCatalogueOffersItem:
    """
    Attributes:
        key (SeoOfferKey):
        ledger (str): The Zinn® SEO feature id (zs-6xx).
        available (bool):
        currency (SeoOfferCatalogueOffersItemCurrency):
        products (list[SeoOfferCatalogueOffersItemProductsItem]):
        referral (SeoOfferCatalogueOffersItemReferral | Unset): `referral` only: the organization's own referral link
            when it is an approved affiliate.
    """

    key: SeoOfferKey
    ledger: str
    available: bool
    currency: SeoOfferCatalogueOffersItemCurrency
    products: list[SeoOfferCatalogueOffersItemProductsItem]
    referral: SeoOfferCatalogueOffersItemReferral | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        ledger = self.ledger

        available = self.available

        currency = self.currency.value

        products = []
        for products_item_data in self.products:
            products_item = products_item_data.to_dict()
            products.append(products_item)

        referral: dict[str, Any] | Unset = UNSET
        if not isinstance(self.referral, Unset):
            referral = self.referral.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "ledger": ledger,
                "available": available,
                "currency": currency,
                "products": products,
            }
        )
        if referral is not UNSET:
            field_dict["referral"] = referral

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_catalogue_offers_item_products_item import SeoOfferCatalogueOffersItemProductsItem  # noqa: PLC0415
        from ..models.seo_offer_catalogue_offers_item_referral import SeoOfferCatalogueOffersItemReferral  # noqa: PLC0415

        d = dict(src_dict)
        key = SeoOfferKey(d.pop("key"))

        ledger = d.pop("ledger")

        available = d.pop("available")

        currency = SeoOfferCatalogueOffersItemCurrency(d.pop("currency"))

        products = []
        _products = d.pop("products")
        for products_item_data in _products:
            products_item = SeoOfferCatalogueOffersItemProductsItem.from_dict(products_item_data)

            products.append(products_item)

        _referral = d.pop("referral", UNSET)
        referral: SeoOfferCatalogueOffersItemReferral | Unset
        if isinstance(_referral, Unset):
            referral = UNSET
        else:
            referral = SeoOfferCatalogueOffersItemReferral.from_dict(_referral)

        seo_offer_catalogue_offers_item = cls(
            key=key,
            ledger=ledger,
            available=available,
            currency=currency,
            products=products,
            referral=referral,
        )

        seo_offer_catalogue_offers_item.additional_properties = d
        return seo_offer_catalogue_offers_item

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
