from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoV2CatalogueProductsItem")


@_attrs_define
class SeoV2CatalogueProductsItem:
    """
    Attributes:
        code (str):
        name (str):
        category (str):
        price_minor (int): Price in minor units of `currency` (never a float).
        currency (str):
        interval (str): `one_off` or `monthly` (the catalogue's own value).
        screen (str): The plugin screen (view id) that offers it.
        context (str): Where on that screen.
        feature (str): The Zinn® SEO feature id.
        buy_url (str): The product's page in the Zinn® app, naming the account (opened in a new tab; empty when the app
            address is not configured).
        offer (None | str | Unset): The offer (`createSeoOfferOrder`) that orders it into a basket, when there is one;
            null: open `buy_url`.
        offer_product (None | str | Unset): The offer's product key for it.
    """

    code: str
    name: str
    category: str
    price_minor: int
    currency: str
    interval: str
    screen: str
    context: str
    feature: str
    buy_url: str
    offer: None | str | Unset = UNSET
    offer_product: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        category = self.category

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval

        screen = self.screen

        context = self.context

        feature = self.feature

        buy_url = self.buy_url

        offer: None | str | Unset
        if isinstance(self.offer, Unset):
            offer = UNSET
        else:
            offer = self.offer

        offer_product: None | str | Unset
        if isinstance(self.offer_product, Unset):
            offer_product = UNSET
        else:
            offer_product = self.offer_product

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "category": category,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
                "screen": screen,
                "context": context,
                "feature": feature,
                "buy_url": buy_url,
            }
        )
        if offer is not UNSET:
            field_dict["offer"] = offer
        if offer_product is not UNSET:
            field_dict["offer_product"] = offer_product

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        category = d.pop("category")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        screen = d.pop("screen")

        context = d.pop("context")

        feature = d.pop("feature")

        buy_url = d.pop("buy_url")

        def _parse_offer(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        offer = _parse_offer(d.pop("offer", UNSET))

        def _parse_offer_product(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        offer_product = _parse_offer_product(d.pop("offer_product", UNSET))

        seo_v2_catalogue_products_item = cls(
            code=code,
            name=name,
            category=category,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
            screen=screen,
            context=context,
            feature=feature,
            buy_url=buy_url,
            offer=offer,
            offer_product=offer_product,
        )

        seo_v2_catalogue_products_item.additional_properties = d
        return seo_v2_catalogue_products_item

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
