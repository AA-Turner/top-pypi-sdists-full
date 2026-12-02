from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAiMaxFigures")


@_attrs_define
class AdsAiMaxFigures:
    """
    Attributes:
        clicks (int):
        cost_micros (int): Account currency, micros (Google's unit).
        conversions_milli (int): RECORDED conversions x 1000 (MSALLCONV-FU2): every conversion the network recorded,
            biddable goal or not.
        value_micros (int):
        searches (int): Distinct searches.
    """

    clicks: int
    cost_micros: int
    conversions_milli: int
    value_micros: int
    searches: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        clicks = self.clicks

        cost_micros = self.cost_micros

        conversions_milli = self.conversions_milli

        value_micros = self.value_micros

        searches = self.searches

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "clicks": clicks,
                "cost_micros": cost_micros,
                "conversions_milli": conversions_milli,
                "value_micros": value_micros,
                "searches": searches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        conversions_milli = d.pop("conversions_milli")

        value_micros = d.pop("value_micros")

        searches = d.pop("searches")

        ads_ai_max_figures = cls(
            clicks=clicks,
            cost_micros=cost_micros,
            conversions_milli=conversions_milli,
            value_micros=value_micros,
            searches=searches,
        )

        ads_ai_max_figures.additional_properties = d
        return ads_ai_max_figures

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
