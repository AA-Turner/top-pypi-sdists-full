from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_placement_goal_placement import AdsPlacementGoalPlacement
from ..models.ads_placement_goal_source import AdsPlacementGoalSource

if TYPE_CHECKING:
    from ..models.ads_placement_goal_report_type_0 import AdsPlacementGoalReportType0


T = TypeVar("T", bound="AdsPlacementGoal")


@_attrs_define
class AdsPlacementGoal:
    """One campaign's top-of-page goal and the daily audit's latest reading of it (za-187).

    Attributes:
        campaign_id (str):
        campaign (str):
        keywords (list[str]):
        placement (AdsPlacementGoalPlacement):
        share_pct (int):
        max_cpc_micros (int):
        daily_budget_micros (int):
        source (AdsPlacementGoalSource):
        set_by (None | str):
        updated_at (datetime.datetime | None):
        reported_at (datetime.datetime | None):
        report (AdsPlacementGoalReportType0 | None): The latest measurement and diagnosis (null until the first audit
            after the goal was set).
    """

    campaign_id: str
    campaign: str
    keywords: list[str]
    placement: AdsPlacementGoalPlacement
    share_pct: int
    max_cpc_micros: int
    daily_budget_micros: int
    source: AdsPlacementGoalSource
    set_by: None | str
    updated_at: datetime.datetime | None
    reported_at: datetime.datetime | None
    report: AdsPlacementGoalReportType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_placement_goal_report_type_0 import AdsPlacementGoalReportType0  # noqa: PLC0415

        campaign_id = self.campaign_id

        campaign = self.campaign

        keywords = self.keywords

        placement = self.placement.value

        share_pct = self.share_pct

        max_cpc_micros = self.max_cpc_micros

        daily_budget_micros = self.daily_budget_micros

        source = self.source.value

        set_by: None | str
        set_by = self.set_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        reported_at: None | str
        if isinstance(self.reported_at, datetime.datetime):
            reported_at = self.reported_at.isoformat()
        else:
            reported_at = self.reported_at

        report: dict[str, Any] | None
        if isinstance(self.report, AdsPlacementGoalReportType0):
            report = self.report.to_dict()
        else:
            report = self.report

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "keywords": keywords,
                "placement": placement,
                "share_pct": share_pct,
                "max_cpc_micros": max_cpc_micros,
                "daily_budget_micros": daily_budget_micros,
                "source": source,
                "set_by": set_by,
                "updated_at": updated_at,
                "reported_at": reported_at,
                "report": report,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_placement_goal_report_type_0 import AdsPlacementGoalReportType0  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        keywords = cast(list[str], d.pop("keywords"))

        placement = AdsPlacementGoalPlacement(d.pop("placement"))

        share_pct = d.pop("share_pct")

        max_cpc_micros = d.pop("max_cpc_micros")

        daily_budget_micros = d.pop("daily_budget_micros")

        source = AdsPlacementGoalSource(d.pop("source"))

        def _parse_set_by(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        set_by = _parse_set_by(d.pop("set_by"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        def _parse_reported_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reported_at_type_0 = datetime.datetime.fromisoformat(data)

                return reported_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reported_at = _parse_reported_at(d.pop("reported_at"))

        def _parse_report(data: object) -> AdsPlacementGoalReportType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                report_type_0 = AdsPlacementGoalReportType0.from_dict(data)

                return report_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsPlacementGoalReportType0 | None, data)

        report = _parse_report(d.pop("report"))

        ads_placement_goal = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            keywords=keywords,
            placement=placement,
            share_pct=share_pct,
            max_cpc_micros=max_cpc_micros,
            daily_budget_micros=daily_budget_micros,
            source=source,
            set_by=set_by,
            updated_at=updated_at,
            reported_at=reported_at,
            report=report,
        )

        ads_placement_goal.additional_properties = d
        return ads_placement_goal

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
