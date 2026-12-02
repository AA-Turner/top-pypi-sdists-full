from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_build_market import AdsBuildMarket
    from ..models.ads_site_language import AdsSiteLanguage


T = TypeVar("T", bound="UpdateAdsBuildBody")


@_attrs_define
class UpdateAdsBuildBody:
    """
    Attributes:
        monthly_budget_minor (int | Unset):
        currency (str | Unset):
        markets (list[AdsBuildMarket] | Unset):
        offer (str | Unset):
        offers_free (bool | Unset): za-251 (NEGPLAN): "This product has a free plan / free listing". `true`: the plan
            adds no "free" class negative (free, for free, gratis, freebie…) and keeps "free …" searches as keywords;
            `false` (the default): they are blocked.
        languages (list[AdsSiteLanguage | str] | Unset): za-106: confirm or override the detected site languages —
            Google codes, or rows with the language's own https address. `[]` = use what was detected.
    """

    monthly_budget_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    markets: list[AdsBuildMarket] | Unset = UNSET
    offer: str | Unset = UNSET
    offers_free: bool | Unset = UNSET
    languages: list[AdsSiteLanguage | str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_site_language import AdsSiteLanguage  # noqa: PLC0415

        monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        markets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.markets, Unset):
            markets = []
            for markets_item_data in self.markets:
                markets_item = markets_item_data.to_dict()
                markets.append(markets_item)

        offer = self.offer

        offers_free = self.offers_free

        languages: list[dict[str, Any] | str] | Unset = UNSET
        if not isinstance(self.languages, Unset):
            languages = []
            for languages_item_data in self.languages:
                languages_item: dict[str, Any] | str
                if isinstance(languages_item_data, AdsSiteLanguage):
                    languages_item = languages_item_data.to_dict()
                else:
                    languages_item = languages_item_data
                languages.append(languages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if markets is not UNSET:
            field_dict["markets"] = markets
        if offer is not UNSET:
            field_dict["offer"] = offer
        if offers_free is not UNSET:
            field_dict["offers_free"] = offers_free
        if languages is not UNSET:
            field_dict["languages"] = languages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_build_market import AdsBuildMarket  # noqa: PLC0415
        from ..models.ads_site_language import AdsSiteLanguage  # noqa: PLC0415

        d = dict(src_dict)
        monthly_budget_minor = d.pop("monthly_budget_minor", UNSET)

        currency = d.pop("currency", UNSET)

        _markets = d.pop("markets", UNSET)
        markets: list[AdsBuildMarket] | Unset = UNSET
        if _markets is not UNSET:
            markets = []
            for markets_item_data in _markets:
                markets_item = AdsBuildMarket.from_dict(markets_item_data)

                markets.append(markets_item)

        offer = d.pop("offer", UNSET)

        offers_free = d.pop("offers_free", UNSET)

        _languages = d.pop("languages", UNSET)
        languages: list[AdsSiteLanguage | str] | Unset = UNSET
        if _languages is not UNSET:
            languages = []
            for languages_item_data in _languages:

                def _parse_languages_item(data: object) -> AdsSiteLanguage | str:
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        languages_item_type_1 = AdsSiteLanguage.from_dict(data)

                        return languages_item_type_1
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    return cast(AdsSiteLanguage | str, data)

                languages_item = _parse_languages_item(languages_item_data)

                languages.append(languages_item)

        update_ads_build_body = cls(
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            markets=markets,
            offer=offer,
            offers_free=offers_free,
            languages=languages,
        )

        update_ads_build_body.additional_properties = d
        return update_ads_build_body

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
