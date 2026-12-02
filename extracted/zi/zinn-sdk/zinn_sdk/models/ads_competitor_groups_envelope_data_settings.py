from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_competitor_groups_switch import AdsCompetitorGroupsSwitch
    from ..models.ads_competitor_groups_threshold import AdsCompetitorGroupsThreshold


T = TypeVar("T", bound="AdsCompetitorGroupsEnvelopeDataSettings")


@_attrs_define
class AdsCompetitorGroupsEnvelopeDataSettings:
    """
    Attributes:
        block_free_hosts (AdsCompetitorGroupsSwitch):
        block_off_market (AdsCompetitorGroupsSwitch):
        min_impressions (AdsCompetitorGroupsThreshold):
        min_clicks (AdsCompetitorGroupsThreshold):
        lookback_days (AdsCompetitorGroupsThreshold):
        max_keywords (AdsCompetitorGroupsThreshold):
    """

    block_free_hosts: AdsCompetitorGroupsSwitch
    block_off_market: AdsCompetitorGroupsSwitch
    min_impressions: AdsCompetitorGroupsThreshold
    min_clicks: AdsCompetitorGroupsThreshold
    lookback_days: AdsCompetitorGroupsThreshold
    max_keywords: AdsCompetitorGroupsThreshold
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        block_free_hosts = self.block_free_hosts.to_dict()

        block_off_market = self.block_off_market.to_dict()

        min_impressions = self.min_impressions.to_dict()

        min_clicks = self.min_clicks.to_dict()

        lookback_days = self.lookback_days.to_dict()

        max_keywords = self.max_keywords.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "block_free_hosts": block_free_hosts,
                "block_off_market": block_off_market,
                "min_impressions": min_impressions,
                "min_clicks": min_clicks,
                "lookback_days": lookback_days,
                "max_keywords": max_keywords,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_competitor_groups_switch import AdsCompetitorGroupsSwitch  # noqa: PLC0415
        from ..models.ads_competitor_groups_threshold import AdsCompetitorGroupsThreshold  # noqa: PLC0415

        d = dict(src_dict)
        block_free_hosts = AdsCompetitorGroupsSwitch.from_dict(d.pop("block_free_hosts"))

        block_off_market = AdsCompetitorGroupsSwitch.from_dict(d.pop("block_off_market"))

        min_impressions = AdsCompetitorGroupsThreshold.from_dict(d.pop("min_impressions"))

        min_clicks = AdsCompetitorGroupsThreshold.from_dict(d.pop("min_clicks"))

        lookback_days = AdsCompetitorGroupsThreshold.from_dict(d.pop("lookback_days"))

        max_keywords = AdsCompetitorGroupsThreshold.from_dict(d.pop("max_keywords"))

        ads_competitor_groups_envelope_data_settings = cls(
            block_free_hosts=block_free_hosts,
            block_off_market=block_off_market,
            min_impressions=min_impressions,
            min_clicks=min_clicks,
            lookback_days=lookback_days,
            max_keywords=max_keywords,
        )

        ads_competitor_groups_envelope_data_settings.additional_properties = d
        return ads_competitor_groups_envelope_data_settings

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
