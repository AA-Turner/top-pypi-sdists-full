from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAuditRunSummaryLearningHeld")


@_attrs_define
class AdsAuditRunSummaryLearningHeld:
    """za-326: the proposals a learning rule held, per rule code — `bid_strategy` (our 14-day freeze after a bid-strategy
    switch), `meta_learning_phase` (Meta reports the ad set as learning), `tiktok_learning_phase` (TikTok's first 7 days
    / 25 results). Each network's rule comes from the network registry; a Google negative or exclusion is never held
    (Google: targeting changes never trigger Learning). Absent when none.

    """

    additional_properties: dict[str, int] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_audit_run_summary_learning_held = cls()

        ads_audit_run_summary_learning_held.additional_properties = d
        return ads_audit_run_summary_learning_held

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> int:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: int) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
