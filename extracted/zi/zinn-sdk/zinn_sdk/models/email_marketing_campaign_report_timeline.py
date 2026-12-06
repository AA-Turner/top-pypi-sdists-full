from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_report_timeline_unit import EmailMarketingCampaignReportTimelineUnit

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_report_timeline_points_item import (
        EmailMarketingCampaignReportTimelinePointsItem,
    )


T = TypeVar("T", bound="EmailMarketingCampaignReportTimeline")


@_attrs_define
class EmailMarketingCampaignReportTimeline:
    """P5-014: distinct people who opened / clicked in each hour (each day once the events span more than 72 hours), from
    the first event to the last, quiet buckets as zeros. Frozen with the totals when the events are rolled up; a
    campaign rolled up before the timeline existed returns no points.

        Attributes:
            unit (EmailMarketingCampaignReportTimelineUnit):
            points (list[EmailMarketingCampaignReportTimelinePointsItem]):
    """

    unit: EmailMarketingCampaignReportTimelineUnit
    points: list[EmailMarketingCampaignReportTimelinePointsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        unit = self.unit.value

        points = []
        for points_item_data in self.points:
            points_item = points_item_data.to_dict()
            points.append(points_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "unit": unit,
                "points": points,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_report_timeline_points_item import (
            EmailMarketingCampaignReportTimelinePointsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        unit = EmailMarketingCampaignReportTimelineUnit(d.pop("unit"))

        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = EmailMarketingCampaignReportTimelinePointsItem.from_dict(points_item_data)

            points.append(points_item)

        email_marketing_campaign_report_timeline = cls(
            unit=unit,
            points=points,
        )

        email_marketing_campaign_report_timeline.additional_properties = d
        return email_marketing_campaign_report_timeline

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
