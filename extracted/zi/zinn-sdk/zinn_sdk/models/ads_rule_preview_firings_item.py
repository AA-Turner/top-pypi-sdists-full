from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsRulePreviewFiringsItem")


@_attrs_define
class AdsRulePreviewFiringsItem:
    """
    Attributes:
        day (datetime.date):
        campaign_id (str):
        campaign (str):
        value (int): The reading, in the metric's unit.
        action (str):
    """

    day: datetime.date
    campaign_id: str
    campaign: str
    value: int
    action: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        campaign_id = self.campaign_id

        campaign = self.campaign

        value = self.value

        action = self.action

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "value": value,
                "action": action,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        value = d.pop("value")

        action = d.pop("action")

        ads_rule_preview_firings_item = cls(
            day=day,
            campaign_id=campaign_id,
            campaign=campaign,
            value=value,
            action=action,
        )

        ads_rule_preview_firings_item.additional_properties = d
        return ads_rule_preview_firings_item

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
