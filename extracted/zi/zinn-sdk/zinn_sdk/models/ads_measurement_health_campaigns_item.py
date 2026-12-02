from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdsMeasurementHealthCampaignsItem")


@_attrs_define
class AdsMeasurementHealthCampaignsItem:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        score_bp (int):
    """

    campaign_id: str
    campaign: str
    score_bp: int

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        score_bp = self.score_bp

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "score_bp": score_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        score_bp = d.pop("score_bp")

        ads_measurement_health_campaigns_item = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            score_bp=score_bp,
        )

        return ads_measurement_health_campaigns_item
