from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_account_checks_recommendations_data_item_outcome import AdsAccountChecksRecommendationsDataItemOutcome

T = TypeVar("T", bound="AdsAccountChecksRecommendationsDataItem")


@_attrs_define
class AdsAccountChecksRecommendationsDataItem:
    """
    Attributes:
        google_type (str):
        outcome (AdsAccountChecksRecommendationsDataItemOutcome):
        campaign (str):
        reviewed_at (datetime.datetime):
    """

    google_type: str
    outcome: AdsAccountChecksRecommendationsDataItemOutcome
    campaign: str
    reviewed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        google_type = self.google_type

        outcome = self.outcome.value

        campaign = self.campaign

        reviewed_at = self.reviewed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "google_type": google_type,
                "outcome": outcome,
                "campaign": campaign,
                "reviewed_at": reviewed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        google_type = d.pop("google_type")

        outcome = AdsAccountChecksRecommendationsDataItemOutcome(d.pop("outcome"))

        campaign = d.pop("campaign")

        reviewed_at = datetime.datetime.fromisoformat(d.pop("reviewed_at"))

        ads_account_checks_recommendations_data_item = cls(
            google_type=google_type,
            outcome=outcome,
            campaign=campaign,
            reviewed_at=reviewed_at,
        )

        ads_account_checks_recommendations_data_item.additional_properties = d
        return ads_account_checks_recommendations_data_item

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
