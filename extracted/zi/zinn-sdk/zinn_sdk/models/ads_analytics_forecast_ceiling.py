from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_forecast_ceiling_source import AdsAnalyticsForecastCeilingSource

T = TypeVar("T", bound="AdsAnalyticsForecastCeiling")


@_attrs_define
class AdsAnalyticsForecastCeiling:
    """
    Attributes:
        comparable (bool):
        complete (bool):
        micros (int | None):
        source (AdsAnalyticsForecastCeilingSource):
        missing (int):
    """

    comparable: bool
    complete: bool
    micros: int | None
    source: AdsAnalyticsForecastCeilingSource
    missing: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        comparable = self.comparable

        complete = self.complete

        micros: int | None
        micros = self.micros

        source = self.source.value

        missing = self.missing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "comparable": comparable,
                "complete": complete,
                "micros": micros,
                "source": source,
                "missing": missing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        comparable = d.pop("comparable")

        complete = d.pop("complete")

        def _parse_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        micros = _parse_micros(d.pop("micros"))

        source = AdsAnalyticsForecastCeilingSource(d.pop("source"))

        missing = d.pop("missing")

        ads_analytics_forecast_ceiling = cls(
            comparable=comparable,
            complete=complete,
            micros=micros,
            source=source,
            missing=missing,
        )

        ads_analytics_forecast_ceiling.additional_properties = d
        return ads_analytics_forecast_ceiling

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
