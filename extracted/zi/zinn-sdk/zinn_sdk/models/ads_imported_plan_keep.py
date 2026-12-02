from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_imported_plan_figures import AdsImportedPlanFigures


T = TypeVar("T", bound="AdsImportedPlanKeep")


@_attrs_define
class AdsImportedPlanKeep:
    """
    Attributes:
        campaigns (list[AdsImportedPlanFigures] | Unset):
        keywords (list[AdsImportedPlanFigures] | Unset):
        countries (list[AdsImportedPlanFigures] | Unset):
    """

    campaigns: list[AdsImportedPlanFigures] | Unset = UNSET
    keywords: list[AdsImportedPlanFigures] | Unset = UNSET
    countries: list[AdsImportedPlanFigures] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaigns: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.campaigns, Unset):
            campaigns = []
            for campaigns_item_data in self.campaigns:
                campaigns_item = campaigns_item_data.to_dict()
                campaigns.append(campaigns_item)

        keywords: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = []
            for keywords_item_data in self.keywords:
                keywords_item = keywords_item_data.to_dict()
                keywords.append(keywords_item)

        countries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.countries, Unset):
            countries = []
            for countries_item_data in self.countries:
                countries_item = countries_item_data.to_dict()
                countries.append(countries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if campaigns is not UNSET:
            field_dict["campaigns"] = campaigns
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if countries is not UNSET:
            field_dict["countries"] = countries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_imported_plan_figures import AdsImportedPlanFigures  # noqa: PLC0415

        d = dict(src_dict)
        _campaigns = d.pop("campaigns", UNSET)
        campaigns: list[AdsImportedPlanFigures] | Unset = UNSET
        if _campaigns is not UNSET:
            campaigns = []
            for campaigns_item_data in _campaigns:
                campaigns_item = AdsImportedPlanFigures.from_dict(campaigns_item_data)

                campaigns.append(campaigns_item)

        _keywords = d.pop("keywords", UNSET)
        keywords: list[AdsImportedPlanFigures] | Unset = UNSET
        if _keywords is not UNSET:
            keywords = []
            for keywords_item_data in _keywords:
                keywords_item = AdsImportedPlanFigures.from_dict(keywords_item_data)

                keywords.append(keywords_item)

        _countries = d.pop("countries", UNSET)
        countries: list[AdsImportedPlanFigures] | Unset = UNSET
        if _countries is not UNSET:
            countries = []
            for countries_item_data in _countries:
                countries_item = AdsImportedPlanFigures.from_dict(countries_item_data)

                countries.append(countries_item)

        ads_imported_plan_keep = cls(
            campaigns=campaigns,
            keywords=keywords,
            countries=countries,
        )

        ads_imported_plan_keep.additional_properties = d
        return ads_imported_plan_keep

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
