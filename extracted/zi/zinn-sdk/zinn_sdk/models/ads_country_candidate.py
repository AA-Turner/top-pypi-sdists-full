from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_country_candidate_standing import AdsCountryCandidateStanding

T = TypeVar("T", bound="AdsCountryCandidate")


@_attrs_define
class AdsCountryCandidate:
    """A country that converted in 30 days inside campaigns that are not its own (za-75).

    Attributes:
        country (str): ISO 3166-1 alpha-2 code.
        clicks (int):
        conversions (float):
        cost_micros (int):
        cost_per_conversion_micros (int | None):
        standing (AdsCountryCandidateStanding):
    """

    country: str
    clicks: int
    conversions: float
    cost_micros: int
    cost_per_conversion_micros: int | None
    standing: AdsCountryCandidateStanding
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        clicks = self.clicks

        conversions = self.conversions

        cost_micros = self.cost_micros

        cost_per_conversion_micros: int | None
        cost_per_conversion_micros = self.cost_per_conversion_micros

        standing = self.standing.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "clicks": clicks,
                "conversions": conversions,
                "cost_micros": cost_micros,
                "cost_per_conversion_micros": cost_per_conversion_micros,
                "standing": standing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        clicks = d.pop("clicks")

        conversions = d.pop("conversions")

        cost_micros = d.pop("cost_micros")

        def _parse_cost_per_conversion_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_per_conversion_micros = _parse_cost_per_conversion_micros(d.pop("cost_per_conversion_micros"))

        standing = AdsCountryCandidateStanding(d.pop("standing"))

        ads_country_candidate = cls(
            country=country,
            clicks=clicks,
            conversions=conversions,
            cost_micros=cost_micros,
            cost_per_conversion_micros=cost_per_conversion_micros,
            standing=standing,
        )

        ads_country_candidate.additional_properties = d
        return ads_country_candidate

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
