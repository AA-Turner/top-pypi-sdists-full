from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rule_preview_held_item_reason import AdsRulePreviewHeldItemReason

T = TypeVar("T", bound="AdsRulePreviewHeldItem")


@_attrs_define
class AdsRulePreviewHeldItem:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        reason (AdsRulePreviewHeldItemReason):
    """

    campaign_id: str
    campaign: str
    reason: AdsRulePreviewHeldItemReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        reason = AdsRulePreviewHeldItemReason(d.pop("reason"))

        ads_rule_preview_held_item = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            reason=reason,
        )

        ads_rule_preview_held_item.additional_properties = d
        return ads_rule_preview_held_item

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
