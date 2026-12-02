from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetAdsAdQualityResponse200ReportType0RewritesItem")


@_attrs_define
class GetAdsAdQualityResponse200ReportType0RewritesItem:
    """
    Attributes:
        change_id (UUID | Unset):
        status (str | Unset):
        old_ad (str | Unset):
        round_ (int | Unset):
        strength_before (str | Unset):
        score_after (str | Unset):
        retired (bool | Unset):
        proposed_at (datetime.datetime | Unset):
    """

    change_id: UUID | Unset = UNSET
    status: str | Unset = UNSET
    old_ad: str | Unset = UNSET
    round_: int | Unset = UNSET
    strength_before: str | Unset = UNSET
    score_after: str | Unset = UNSET
    retired: bool | Unset = UNSET
    proposed_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        change_id: str | Unset = UNSET
        if not isinstance(self.change_id, Unset):
            change_id = str(self.change_id)

        status = self.status

        old_ad = self.old_ad

        round_ = self.round_

        strength_before = self.strength_before

        score_after = self.score_after

        retired = self.retired

        proposed_at: str | Unset = UNSET
        if not isinstance(self.proposed_at, Unset):
            proposed_at = self.proposed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if status is not UNSET:
            field_dict["status"] = status
        if old_ad is not UNSET:
            field_dict["old_ad"] = old_ad
        if round_ is not UNSET:
            field_dict["round"] = round_
        if strength_before is not UNSET:
            field_dict["strength_before"] = strength_before
        if score_after is not UNSET:
            field_dict["score_after"] = score_after
        if retired is not UNSET:
            field_dict["retired"] = retired
        if proposed_at is not UNSET:
            field_dict["proposed_at"] = proposed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _change_id = d.pop("change_id", UNSET)
        change_id: UUID | Unset
        if isinstance(_change_id, Unset):
            change_id = UNSET
        else:
            change_id = UUID(_change_id)

        status = d.pop("status", UNSET)

        old_ad = d.pop("old_ad", UNSET)

        round_ = d.pop("round", UNSET)

        strength_before = d.pop("strength_before", UNSET)

        score_after = d.pop("score_after", UNSET)

        retired = d.pop("retired", UNSET)

        _proposed_at = d.pop("proposed_at", UNSET)
        proposed_at: datetime.datetime | Unset
        if isinstance(_proposed_at, Unset):
            proposed_at = UNSET
        else:
            proposed_at = datetime.datetime.fromisoformat(_proposed_at)

        get_ads_ad_quality_response_200_report_type_0_rewrites_item = cls(
            change_id=change_id,
            status=status,
            old_ad=old_ad,
            round_=round_,
            strength_before=strength_before,
            score_after=score_after,
            retired=retired,
            proposed_at=proposed_at,
        )

        get_ads_ad_quality_response_200_report_type_0_rewrites_item.additional_properties = d
        return get_ads_ad_quality_response_200_report_type_0_rewrites_item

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
