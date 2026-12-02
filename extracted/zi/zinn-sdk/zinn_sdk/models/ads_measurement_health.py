from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.ads_measurement_health_automation_item import AdsMeasurementHealthAutomationItem
    from ..models.ads_measurement_health_campaigns_item import AdsMeasurementHealthCampaignsItem
    from ..models.ads_measurement_health_goals import AdsMeasurementHealthGoals
    from ..models.ads_measurement_health_trend_item import AdsMeasurementHealthTrendItem
    from ..models.ads_measurement_health_uploads import AdsMeasurementHealthUploads


T = TypeVar("T", bound="AdsMeasurementHealth")


@_attrs_define
class AdsMeasurementHealth:
    """ADSOPT (za-253, docs/1006 §ADSOPT) — what the audit's measurement-health step stored.

    Attributes:
        connection_id (UUID):
        checked_at (datetime.datetime | None):
        score_bp (int | None):
        trend (list[AdsMeasurementHealthTrendItem]):
        campaigns (list[AdsMeasurementHealthCampaignsItem]):
        goals (AdsMeasurementHealthGoals):
        uploads (AdsMeasurementHealthUploads):
        automation (list[AdsMeasurementHealthAutomationItem]):
    """

    connection_id: UUID
    checked_at: datetime.datetime | None
    score_bp: int | None
    trend: list[AdsMeasurementHealthTrendItem]
    campaigns: list[AdsMeasurementHealthCampaignsItem]
    goals: AdsMeasurementHealthGoals
    uploads: AdsMeasurementHealthUploads
    automation: list[AdsMeasurementHealthAutomationItem]

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        score_bp: int | None
        score_bp = self.score_bp

        trend = []
        for trend_item_data in self.trend:
            trend_item = trend_item_data.to_dict()
            trend.append(trend_item)

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        goals = self.goals.to_dict()

        uploads = self.uploads.to_dict()

        automation = []
        for automation_item_data in self.automation:
            automation_item = automation_item_data.to_dict()
            automation.append(automation_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "connection_id": connection_id,
                "checked_at": checked_at,
                "score_bp": score_bp,
                "trend": trend,
                "campaigns": campaigns,
                "goals": goals,
                "uploads": uploads,
                "automation": automation,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_measurement_health_automation_item import AdsMeasurementHealthAutomationItem  # noqa: PLC0415
        from ..models.ads_measurement_health_campaigns_item import AdsMeasurementHealthCampaignsItem  # noqa: PLC0415
        from ..models.ads_measurement_health_goals import AdsMeasurementHealthGoals  # noqa: PLC0415
        from ..models.ads_measurement_health_trend_item import AdsMeasurementHealthTrendItem  # noqa: PLC0415
        from ..models.ads_measurement_health_uploads import AdsMeasurementHealthUploads  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        def _parse_score_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score_bp = _parse_score_bp(d.pop("score_bp"))

        trend = []
        _trend = d.pop("trend")
        for trend_item_data in _trend:
            trend_item = AdsMeasurementHealthTrendItem.from_dict(trend_item_data)

            trend.append(trend_item)

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsMeasurementHealthCampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        goals = AdsMeasurementHealthGoals.from_dict(d.pop("goals"))

        uploads = AdsMeasurementHealthUploads.from_dict(d.pop("uploads"))

        automation = []
        _automation = d.pop("automation")
        for automation_item_data in _automation:
            automation_item = AdsMeasurementHealthAutomationItem.from_dict(automation_item_data)

            automation.append(automation_item)

        ads_measurement_health = cls(
            connection_id=connection_id,
            checked_at=checked_at,
            score_bp=score_bp,
            trend=trend,
            campaigns=campaigns,
            goals=goals,
            uploads=uploads,
            automation=automation,
        )

        return ads_measurement_health
