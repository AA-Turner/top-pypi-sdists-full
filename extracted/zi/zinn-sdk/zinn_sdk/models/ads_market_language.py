from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_market_language_code import AdsMarketLanguageCode

if TYPE_CHECKING:
    from ..models.ads_market_language_offer_type_0 import AdsMarketLanguageOfferType0


T = TypeVar("T", bound="AdsMarketLanguage")


@_attrs_define
class AdsMarketLanguage:
    """
    Attributes:
        country (str):
        language (str):
        ok (bool):
        code (AdsMarketLanguageCode):
        url (str): Where this market's ads land (its language's page).
        reach_via (list[str]): Languages Google serves that reach the country instead (za-113).
        offer (AdsMarketLanguageOfferType0 | None): The Tranzly offer for a language the site has no version in
            (za-108).
    """

    country: str
    language: str
    ok: bool
    code: AdsMarketLanguageCode
    url: str
    reach_via: list[str]
    offer: AdsMarketLanguageOfferType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_market_language_offer_type_0 import AdsMarketLanguageOfferType0  # noqa: PLC0415

        country = self.country

        language = self.language

        ok = self.ok

        code = self.code.value

        url = self.url

        reach_via = self.reach_via

        offer: dict[str, Any] | None
        if isinstance(self.offer, AdsMarketLanguageOfferType0):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "language": language,
                "ok": ok,
                "code": code,
                "url": url,
                "reach_via": reach_via,
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_market_language_offer_type_0 import AdsMarketLanguageOfferType0  # noqa: PLC0415

        d = dict(src_dict)
        country = d.pop("country")

        language = d.pop("language")

        ok = d.pop("ok")

        code = AdsMarketLanguageCode(d.pop("code"))

        url = d.pop("url")

        reach_via = cast(list[str], d.pop("reach_via"))

        def _parse_offer(data: object) -> AdsMarketLanguageOfferType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = AdsMarketLanguageOfferType0.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsMarketLanguageOfferType0 | None, data)

        offer = _parse_offer(d.pop("offer"))

        ads_market_language = cls(
            country=country,
            language=language,
            ok=ok,
            code=code,
            url=url,
            reach_via=reach_via,
            offer=offer,
        )

        ads_market_language.additional_properties = d
        return ads_market_language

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
