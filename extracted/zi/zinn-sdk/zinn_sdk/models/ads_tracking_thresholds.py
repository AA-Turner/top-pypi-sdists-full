from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsTrackingThresholds")


@_attrs_define
class AdsTrackingThresholds:
    """
    Attributes:
        gap_pct (int):
        min_outcomes (int):
        days (int):
        processing_days (int):
        recovery_window_days (int):
    """

    gap_pct: int
    min_outcomes: int
    days: int
    processing_days: int
    recovery_window_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        gap_pct = self.gap_pct

        min_outcomes = self.min_outcomes

        days = self.days

        processing_days = self.processing_days

        recovery_window_days = self.recovery_window_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gap_pct": gap_pct,
                "min_outcomes": min_outcomes,
                "days": days,
                "processing_days": processing_days,
                "recovery_window_days": recovery_window_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        gap_pct = d.pop("gap_pct")

        min_outcomes = d.pop("min_outcomes")

        days = d.pop("days")

        processing_days = d.pop("processing_days")

        recovery_window_days = d.pop("recovery_window_days")

        ads_tracking_thresholds = cls(
            gap_pct=gap_pct,
            min_outcomes=min_outcomes,
            days=days,
            processing_days=processing_days,
            recovery_window_days=recovery_window_days,
        )

        ads_tracking_thresholds.additional_properties = d
        return ads_tracking_thresholds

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
