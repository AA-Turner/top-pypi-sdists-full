from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_crux_metric_rating_type_1 import SeoCruxMetricRatingType1
from ..models.seo_crux_metric_rating_type_2_type_1 import SeoCruxMetricRatingType2Type1
from ..models.seo_crux_metric_rating_type_3_type_1 import SeoCruxMetricRatingType3Type1
from ..models.seo_crux_metric_unit import SeoCruxMetricUnit
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoCruxMetric")


@_attrs_define
class SeoCruxMetric:
    """
    Attributes:
        p75 (float | None):
        unit (SeoCruxMetricUnit):
        rating (None | SeoCruxMetricRatingType1 | SeoCruxMetricRatingType2Type1 | SeoCruxMetricRatingType3Type1):
        good (float | Unset): Share of visits rated good (0-1).
        needs_improvement (float | Unset):
        poor (float | Unset):
    """

    p75: float | None
    unit: SeoCruxMetricUnit
    rating: None | SeoCruxMetricRatingType1 | SeoCruxMetricRatingType2Type1 | SeoCruxMetricRatingType3Type1
    good: float | Unset = UNSET
    needs_improvement: float | Unset = UNSET
    poor: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        p75: float | None
        p75 = self.p75

        unit = self.unit.value

        rating: None | str
        if isinstance(self.rating, SeoCruxMetricRatingType1):
            rating = self.rating.value
        elif isinstance(self.rating, SeoCruxMetricRatingType2Type1):
            rating = self.rating.value
        elif isinstance(self.rating, SeoCruxMetricRatingType3Type1):
            rating = self.rating.value
        else:
            rating = self.rating

        good = self.good

        needs_improvement = self.needs_improvement

        poor = self.poor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "p75": p75,
                "unit": unit,
                "rating": rating,
            }
        )
        if good is not UNSET:
            field_dict["good"] = good
        if needs_improvement is not UNSET:
            field_dict["needs_improvement"] = needs_improvement
        if poor is not UNSET:
            field_dict["poor"] = poor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_p75(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        p75 = _parse_p75(d.pop("p75"))

        unit = SeoCruxMetricUnit(d.pop("unit"))

        def _parse_rating(
            data: object,
        ) -> None | SeoCruxMetricRatingType1 | SeoCruxMetricRatingType2Type1 | SeoCruxMetricRatingType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_1 = SeoCruxMetricRatingType1(data)

                return rating_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_2_type_1 = SeoCruxMetricRatingType2Type1(data)

                return rating_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rating_type_3_type_1 = SeoCruxMetricRatingType3Type1(data)

                return rating_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None | SeoCruxMetricRatingType1 | SeoCruxMetricRatingType2Type1 | SeoCruxMetricRatingType3Type1, data
            )

        rating = _parse_rating(d.pop("rating"))

        good = d.pop("good", UNSET)

        needs_improvement = d.pop("needs_improvement", UNSET)

        poor = d.pop("poor", UNSET)

        seo_crux_metric = cls(
            p75=p75,
            unit=unit,
            rating=rating,
            good=good,
            needs_improvement=needs_improvement,
            poor=poor,
        )

        seo_crux_metric.additional_properties = d
        return seo_crux_metric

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
