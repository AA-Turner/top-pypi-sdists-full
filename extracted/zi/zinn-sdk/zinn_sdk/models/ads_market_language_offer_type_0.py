from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_market_language_offer_type_0_product import AdsMarketLanguageOfferType0Product
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsMarketLanguageOfferType0")


@_attrs_define
class AdsMarketLanguageOfferType0:
    """The Tranzly offer for a language the site has no version in (za-108).

    Attributes:
        language (str | Unset):
        product (AdsMarketLanguageOfferType0Product | Unset):
        url (str | Unset):
    """

    language: str | Unset = UNSET
    product: AdsMarketLanguageOfferType0Product | Unset = UNSET
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        language = self.language

        product: str | Unset = UNSET
        if not isinstance(self.product, Unset):
            product = self.product.value

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if language is not UNSET:
            field_dict["language"] = language
        if product is not UNSET:
            field_dict["product"] = product
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        language = d.pop("language", UNSET)

        _product = d.pop("product", UNSET)
        product: AdsMarketLanguageOfferType0Product | Unset
        if isinstance(_product, Unset):
            product = UNSET
        else:
            product = AdsMarketLanguageOfferType0Product(_product)

        url = d.pop("url", UNSET)

        ads_market_language_offer_type_0 = cls(
            language=language,
            product=product,
            url=url,
        )

        ads_market_language_offer_type_0.additional_properties = d
        return ads_market_language_offer_type_0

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
