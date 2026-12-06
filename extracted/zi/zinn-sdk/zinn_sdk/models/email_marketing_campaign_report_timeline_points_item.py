from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingCampaignReportTimelinePointsItem")


@_attrs_define
class EmailMarketingCampaignReportTimelinePointsItem:
    """
    Attributes:
        at (datetime.datetime): Start of the bucket (UTC).
        opened (int):
        clicked (int):
    """

    at: datetime.datetime
    opened: int
    clicked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        opened = self.opened

        clicked = self.clicked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "opened": opened,
                "clicked": clicked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        opened = d.pop("opened")

        clicked = d.pop("clicked")

        email_marketing_campaign_report_timeline_points_item = cls(
            at=at,
            opened=opened,
            clicked=clicked,
        )

        email_marketing_campaign_report_timeline_points_item.additional_properties = d
        return email_marketing_campaign_report_timeline_points_item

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
