from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_bid_ladder_row_review_type_0_outcome import AdsBidLadderRowReviewType0Outcome

T = TypeVar("T", bound="AdsBidLadderRowReviewType0")


@_attrs_define
class AdsBidLadderRowReviewType0:
    """The measured result 14 days after a switch, per day against the 30 days before.

    Attributes:
        outcome (AdsBidLadderRowReviewType0Outcome):
        days (int):
        conversions_per_day_before (float):
        conversions_per_day_after (float):
        cpa_micros_before (int):
        cpa_micros_after (int):
    """

    outcome: AdsBidLadderRowReviewType0Outcome
    days: int
    conversions_per_day_before: float
    conversions_per_day_after: float
    cpa_micros_before: int
    cpa_micros_after: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        days = self.days

        conversions_per_day_before = self.conversions_per_day_before

        conversions_per_day_after = self.conversions_per_day_after

        cpa_micros_before = self.cpa_micros_before

        cpa_micros_after = self.cpa_micros_after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "days": days,
                "conversions_per_day_before": conversions_per_day_before,
                "conversions_per_day_after": conversions_per_day_after,
                "cpa_micros_before": cpa_micros_before,
                "cpa_micros_after": cpa_micros_after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = AdsBidLadderRowReviewType0Outcome(d.pop("outcome"))

        days = d.pop("days")

        conversions_per_day_before = d.pop("conversions_per_day_before")

        conversions_per_day_after = d.pop("conversions_per_day_after")

        cpa_micros_before = d.pop("cpa_micros_before")

        cpa_micros_after = d.pop("cpa_micros_after")

        ads_bid_ladder_row_review_type_0 = cls(
            outcome=outcome,
            days=days,
            conversions_per_day_before=conversions_per_day_before,
            conversions_per_day_after=conversions_per_day_after,
            cpa_micros_before=cpa_micros_before,
            cpa_micros_after=cpa_micros_after,
        )

        ads_bid_ladder_row_review_type_0.additional_properties = d
        return ads_bid_ladder_row_review_type_0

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
