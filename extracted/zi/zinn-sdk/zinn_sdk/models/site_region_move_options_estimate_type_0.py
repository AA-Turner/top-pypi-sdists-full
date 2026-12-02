from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteRegionMoveOptionsEstimateType0")


@_attrs_define
class SiteRegionMoveOptionsEstimateType0:
    """The MEASURED move time, from click to serving in the new city: the median and p90 in minutes over the newest
    finished moves, re-measured on every staff save of the switch. null while fewer than three moves have finished.

        Attributes:
            median_minutes (int):
            p90_minutes (int):
            sample (int):
            measured_at (datetime.datetime | None):
    """

    median_minutes: int
    p90_minutes: int
    sample: int
    measured_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        median_minutes = self.median_minutes

        p90_minutes = self.p90_minutes

        sample = self.sample

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "median_minutes": median_minutes,
                "p90_minutes": p90_minutes,
                "sample": sample,
                "measured_at": measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        median_minutes = d.pop("median_minutes")

        p90_minutes = d.pop("p90_minutes")

        sample = d.pop("sample")

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        site_region_move_options_estimate_type_0 = cls(
            median_minutes=median_minutes,
            p90_minutes=p90_minutes,
            sample=sample,
            measured_at=measured_at,
        )

        site_region_move_options_estimate_type_0.additional_properties = d
        return site_region_move_options_estimate_type_0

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
