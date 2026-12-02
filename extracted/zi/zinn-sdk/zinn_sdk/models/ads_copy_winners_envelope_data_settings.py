from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_competitor_groups_threshold import AdsCompetitorGroupsThreshold


T = TypeVar("T", bound="AdsCopyWinnersEnvelopeDataSettings")


@_attrs_define
class AdsCopyWinnersEnvelopeDataSettings:
    """
    Attributes:
        min_clicks (AdsCompetitorGroupsThreshold):
        min_conversions (AdsCompetitorGroupsThreshold):
        confidence_pct (AdsCompetitorGroupsThreshold):
        lookback_days (AdsCompetitorGroupsThreshold):
    """

    min_clicks: AdsCompetitorGroupsThreshold
    min_conversions: AdsCompetitorGroupsThreshold
    confidence_pct: AdsCompetitorGroupsThreshold
    lookback_days: AdsCompetitorGroupsThreshold
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        min_clicks = self.min_clicks.to_dict()

        min_conversions = self.min_conversions.to_dict()

        confidence_pct = self.confidence_pct.to_dict()

        lookback_days = self.lookback_days.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "min_clicks": min_clicks,
                "min_conversions": min_conversions,
                "confidence_pct": confidence_pct,
                "lookback_days": lookback_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_competitor_groups_threshold import AdsCompetitorGroupsThreshold  # noqa: PLC0415

        d = dict(src_dict)
        min_clicks = AdsCompetitorGroupsThreshold.from_dict(d.pop("min_clicks"))

        min_conversions = AdsCompetitorGroupsThreshold.from_dict(d.pop("min_conversions"))

        confidence_pct = AdsCompetitorGroupsThreshold.from_dict(d.pop("confidence_pct"))

        lookback_days = AdsCompetitorGroupsThreshold.from_dict(d.pop("lookback_days"))

        ads_copy_winners_envelope_data_settings = cls(
            min_clicks=min_clicks,
            min_conversions=min_conversions,
            confidence_pct=confidence_pct,
            lookback_days=lookback_days,
        )

        ads_copy_winners_envelope_data_settings.additional_properties = d
        return ads_copy_winners_envelope_data_settings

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
