from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_competitor_groups_patch_rivals import AdsCompetitorGroupsPatchRivals


T = TypeVar("T", bound="AdsCompetitorGroupsPatch")


@_attrs_define
class AdsCompetitorGroupsPatch:
    """
    Attributes:
        block_free_hosts (bool | None | Unset): za-71: block searches for a free host. null = Recommended (on).
        block_off_market (bool | None | Unset): za-71: block a local brand searched outside its market. null =
            Recommended (on).
        min_impressions (int | None | Unset):
        min_clicks (int | None | Unset):
        lookback_days (int | None | Unset):
        max_keywords (int | None | Unset):
        rivals (AdsCompetitorGroupsPatchRivals | Unset): za-73: add or dismiss competitors found on the account, by name
            (from `found_rivals`). An unknown name or value refuses the whole request (competitorGroupsInvalid, field
            `rivals`).
    """

    block_free_hosts: bool | None | Unset = UNSET
    block_off_market: bool | None | Unset = UNSET
    min_impressions: int | None | Unset = UNSET
    min_clicks: int | None | Unset = UNSET
    lookback_days: int | None | Unset = UNSET
    max_keywords: int | None | Unset = UNSET
    rivals: AdsCompetitorGroupsPatchRivals | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        block_free_hosts: bool | None | Unset
        if isinstance(self.block_free_hosts, Unset):
            block_free_hosts = UNSET
        else:
            block_free_hosts = self.block_free_hosts

        block_off_market: bool | None | Unset
        if isinstance(self.block_off_market, Unset):
            block_off_market = UNSET
        else:
            block_off_market = self.block_off_market

        min_impressions: int | None | Unset
        if isinstance(self.min_impressions, Unset):
            min_impressions = UNSET
        else:
            min_impressions = self.min_impressions

        min_clicks: int | None | Unset
        if isinstance(self.min_clicks, Unset):
            min_clicks = UNSET
        else:
            min_clicks = self.min_clicks

        lookback_days: int | None | Unset
        if isinstance(self.lookback_days, Unset):
            lookback_days = UNSET
        else:
            lookback_days = self.lookback_days

        max_keywords: int | None | Unset
        if isinstance(self.max_keywords, Unset):
            max_keywords = UNSET
        else:
            max_keywords = self.max_keywords

        rivals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.rivals, Unset):
            rivals = self.rivals.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if block_free_hosts is not UNSET:
            field_dict["block_free_hosts"] = block_free_hosts
        if block_off_market is not UNSET:
            field_dict["block_off_market"] = block_off_market
        if min_impressions is not UNSET:
            field_dict["min_impressions"] = min_impressions
        if min_clicks is not UNSET:
            field_dict["min_clicks"] = min_clicks
        if lookback_days is not UNSET:
            field_dict["lookback_days"] = lookback_days
        if max_keywords is not UNSET:
            field_dict["max_keywords"] = max_keywords
        if rivals is not UNSET:
            field_dict["rivals"] = rivals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_competitor_groups_patch_rivals import AdsCompetitorGroupsPatchRivals  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_block_free_hosts(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        block_free_hosts = _parse_block_free_hosts(d.pop("block_free_hosts", UNSET))

        def _parse_block_off_market(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        block_off_market = _parse_block_off_market(d.pop("block_off_market", UNSET))

        def _parse_min_impressions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_impressions = _parse_min_impressions(d.pop("min_impressions", UNSET))

        def _parse_min_clicks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_clicks = _parse_min_clicks(d.pop("min_clicks", UNSET))

        def _parse_lookback_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        lookback_days = _parse_lookback_days(d.pop("lookback_days", UNSET))

        def _parse_max_keywords(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_keywords = _parse_max_keywords(d.pop("max_keywords", UNSET))

        _rivals = d.pop("rivals", UNSET)
        rivals: AdsCompetitorGroupsPatchRivals | Unset
        if isinstance(_rivals, Unset):
            rivals = UNSET
        else:
            rivals = AdsCompetitorGroupsPatchRivals.from_dict(_rivals)

        ads_competitor_groups_patch = cls(
            block_free_hosts=block_free_hosts,
            block_off_market=block_off_market,
            min_impressions=min_impressions,
            min_clicks=min_clicks,
            lookback_days=lookback_days,
            max_keywords=max_keywords,
            rivals=rivals,
        )

        return ads_competitor_groups_patch
