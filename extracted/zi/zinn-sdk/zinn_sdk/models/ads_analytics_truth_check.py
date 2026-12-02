from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsTruthCheck")


@_attrs_define
class AdsAnalyticsTruthCheck:
    """
    Attributes:
        status (str): The latest daily tracking-truth verdict (za-115).
        gap_pct (int | None):
        window_start (datetime.date):
        window_end (datetime.date):
        real (int):
        credited (int | None):
        checked_at (datetime.datetime):
    """

    status: str
    gap_pct: int | None
    window_start: datetime.date
    window_end: datetime.date
    real: int
    credited: int | None
    checked_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        gap_pct: int | None
        gap_pct = self.gap_pct

        window_start = self.window_start.isoformat()

        window_end = self.window_end.isoformat()

        real = self.real

        credited: int | None
        credited = self.credited

        checked_at = self.checked_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "gap_pct": gap_pct,
                "window_start": window_start,
                "window_end": window_end,
                "real": real,
                "credited": credited,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        def _parse_gap_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gap_pct = _parse_gap_pct(d.pop("gap_pct"))

        window_start = datetime.date.fromisoformat(d.pop("window_start"))

        window_end = datetime.date.fromisoformat(d.pop("window_end"))

        real = d.pop("real")

        def _parse_credited(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credited = _parse_credited(d.pop("credited"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        ads_analytics_truth_check = cls(
            status=status,
            gap_pct=gap_pct,
            window_start=window_start,
            window_end=window_end,
            real=real,
            credited=credited,
            checked_at=checked_at,
        )

        ads_analytics_truth_check.additional_properties = d
        return ads_analytics_truth_check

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
