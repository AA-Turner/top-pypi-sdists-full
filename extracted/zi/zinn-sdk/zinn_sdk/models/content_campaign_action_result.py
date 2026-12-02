from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.content_campaign import ContentCampaign


T = TypeVar("T", bound="ContentCampaignActionResult")


@_attrs_define
class ContentCampaignActionResult:
    """
    Attributes:
        affected (int): How many articles the action actually touched. A campaign of twelve with four already written
            reports `8` for a pause, so a screen can say *"paused 8 of 12"* rather than a silent success that does not match
            what the customer sees.
        campaign (ContentCampaign):
    """

    affected: int
    campaign: ContentCampaign
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        affected = self.affected

        campaign = self.campaign.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "affected": affected,
                "campaign": campaign,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.content_campaign import ContentCampaign  # noqa: PLC0415

        d = dict(src_dict)
        affected = d.pop("affected")

        campaign = ContentCampaign.from_dict(d.pop("campaign"))

        content_campaign_action_result = cls(
            affected=affected,
            campaign=campaign,
        )

        content_campaign_action_result.additional_properties = d
        return content_campaign_action_result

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
