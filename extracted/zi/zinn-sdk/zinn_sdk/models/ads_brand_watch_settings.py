from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_brand_watch_settings_bounds import AdsBrandWatchSettingsBounds
    from ..models.ads_brand_watch_settings_last_check import AdsBrandWatchSettingsLastCheck
    from ..models.ads_brand_watch_settings_recommended import AdsBrandWatchSettingsRecommended


T = TypeVar("T", bound="AdsBrandWatchSettings")


@_attrs_define
class AdsBrandWatchSettings:
    """
    Attributes:
        enabled (bool):
        min_share_pct (int): Auction Insights — another domain's impression share on the brand keywords that counts as
            bidding, in percent.
        top_floor_pct (int): Our absolute-top share on the brand keywords below this (with rank loss) means someone is
            placed above us.
        rank_lost_pct (int): Share of brand impressions lost to ad rank that, with the floor, counts as an unnamed
            bidder.
        min_impressions (int): Brand-keyword impressions in the window below which nothing is judged.
        terms (list[str]): Extra brand terms the customer added (the build plan's brand is always watched).
        recommended (AdsBrandWatchSettingsRecommended): The Recommended value of each threshold ("Reset to
            recommended").
        bounds (AdsBrandWatchSettingsBounds):
        last_check (AdsBrandWatchSettingsLastCheck): The last daily check — `at`, `source` (`auctionInsights` |
            `brandPosition`), `auction_insights` (`available` | `denied`: Google keeps it off the API for most accounts),
            `window_days`, `brand_terms`, `brand_keywords`, `impressions`, `top_share_bp`, `rank_lost_bp`; or `skipped`
            (e.g. `notInGoodStanding`). Empty before the first check.
    """

    enabled: bool
    min_share_pct: int
    top_floor_pct: int
    rank_lost_pct: int
    min_impressions: int
    terms: list[str]
    recommended: AdsBrandWatchSettingsRecommended
    bounds: AdsBrandWatchSettingsBounds
    last_check: AdsBrandWatchSettingsLastCheck
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        min_share_pct = self.min_share_pct

        top_floor_pct = self.top_floor_pct

        rank_lost_pct = self.rank_lost_pct

        min_impressions = self.min_impressions

        terms = self.terms

        recommended = self.recommended.to_dict()

        bounds = self.bounds.to_dict()

        last_check = self.last_check.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "min_share_pct": min_share_pct,
                "top_floor_pct": top_floor_pct,
                "rank_lost_pct": rank_lost_pct,
                "min_impressions": min_impressions,
                "terms": terms,
                "recommended": recommended,
                "bounds": bounds,
                "last_check": last_check,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brand_watch_settings_bounds import AdsBrandWatchSettingsBounds  # noqa: PLC0415
        from ..models.ads_brand_watch_settings_last_check import AdsBrandWatchSettingsLastCheck  # noqa: PLC0415
        from ..models.ads_brand_watch_settings_recommended import AdsBrandWatchSettingsRecommended  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        min_share_pct = d.pop("min_share_pct")

        top_floor_pct = d.pop("top_floor_pct")

        rank_lost_pct = d.pop("rank_lost_pct")

        min_impressions = d.pop("min_impressions")

        terms = cast(list[str], d.pop("terms"))

        recommended = AdsBrandWatchSettingsRecommended.from_dict(d.pop("recommended"))

        bounds = AdsBrandWatchSettingsBounds.from_dict(d.pop("bounds"))

        last_check = AdsBrandWatchSettingsLastCheck.from_dict(d.pop("last_check"))

        ads_brand_watch_settings = cls(
            enabled=enabled,
            min_share_pct=min_share_pct,
            top_floor_pct=top_floor_pct,
            rank_lost_pct=rank_lost_pct,
            min_impressions=min_impressions,
            terms=terms,
            recommended=recommended,
            bounds=bounds,
            last_check=last_check,
        )

        ads_brand_watch_settings.additional_properties = d
        return ads_brand_watch_settings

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
