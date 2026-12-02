from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAcquisitionQualityRule")


@_attrs_define
class AdsAcquisitionQualityRule:
    """
    Attributes:
        min_bad (int):
        min_baseline_paid (int):
        rate_factor (str): A decimal, e.g. 1.5.
        early_cancel_days (int):
    """

    min_bad: int
    min_baseline_paid: int
    rate_factor: str
    early_cancel_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        min_bad = self.min_bad

        min_baseline_paid = self.min_baseline_paid

        rate_factor = self.rate_factor

        early_cancel_days = self.early_cancel_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "min_bad": min_bad,
                "min_baseline_paid": min_baseline_paid,
                "rate_factor": rate_factor,
                "early_cancel_days": early_cancel_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        min_bad = d.pop("min_bad")

        min_baseline_paid = d.pop("min_baseline_paid")

        rate_factor = d.pop("rate_factor")

        early_cancel_days = d.pop("early_cancel_days")

        ads_acquisition_quality_rule = cls(
            min_bad=min_bad,
            min_baseline_paid=min_baseline_paid,
            rate_factor=rate_factor,
            early_cancel_days=early_cancel_days,
        )

        ads_acquisition_quality_rule.additional_properties = d
        return ads_acquisition_quality_rule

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
