from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsBrandWatchBody")


@_attrs_define
class UpdateAdsBrandWatchBody:
    """
    Attributes:
        enabled (bool | Unset):
        min_share_pct (int | None | Unset):
        top_floor_pct (int | None | Unset):
        rank_lost_pct (int | None | Unset):
        min_impressions (int | None | Unset):
        terms (list[str] | Unset):
    """

    enabled: bool | Unset = UNSET
    min_share_pct: int | None | Unset = UNSET
    top_floor_pct: int | None | Unset = UNSET
    rank_lost_pct: int | None | Unset = UNSET
    min_impressions: int | None | Unset = UNSET
    terms: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        min_share_pct: int | None | Unset
        if isinstance(self.min_share_pct, Unset):
            min_share_pct = UNSET
        else:
            min_share_pct = self.min_share_pct

        top_floor_pct: int | None | Unset
        if isinstance(self.top_floor_pct, Unset):
            top_floor_pct = UNSET
        else:
            top_floor_pct = self.top_floor_pct

        rank_lost_pct: int | None | Unset
        if isinstance(self.rank_lost_pct, Unset):
            rank_lost_pct = UNSET
        else:
            rank_lost_pct = self.rank_lost_pct

        min_impressions: int | None | Unset
        if isinstance(self.min_impressions, Unset):
            min_impressions = UNSET
        else:
            min_impressions = self.min_impressions

        terms: list[str] | Unset = UNSET
        if not isinstance(self.terms, Unset):
            terms = self.terms

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if min_share_pct is not UNSET:
            field_dict["min_share_pct"] = min_share_pct
        if top_floor_pct is not UNSET:
            field_dict["top_floor_pct"] = top_floor_pct
        if rank_lost_pct is not UNSET:
            field_dict["rank_lost_pct"] = rank_lost_pct
        if min_impressions is not UNSET:
            field_dict["min_impressions"] = min_impressions
        if terms is not UNSET:
            field_dict["terms"] = terms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        def _parse_min_share_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_share_pct = _parse_min_share_pct(d.pop("min_share_pct", UNSET))

        def _parse_top_floor_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        top_floor_pct = _parse_top_floor_pct(d.pop("top_floor_pct", UNSET))

        def _parse_rank_lost_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rank_lost_pct = _parse_rank_lost_pct(d.pop("rank_lost_pct", UNSET))

        def _parse_min_impressions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_impressions = _parse_min_impressions(d.pop("min_impressions", UNSET))

        terms = cast(list[str], d.pop("terms", UNSET))

        update_ads_brand_watch_body = cls(
            enabled=enabled,
            min_share_pct=min_share_pct,
            top_floor_pct=top_floor_pct,
            rank_lost_pct=rank_lost_pct,
            min_impressions=min_impressions,
            terms=terms,
        )

        return update_ads_brand_watch_body
