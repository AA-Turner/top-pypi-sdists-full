from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsQualityScoreSettingsUpdate")


@_attrs_define
class AdsQualityScoreSettingsUpdate:
    """
    Attributes:
        enabled (bool | Unset):
        max_score (int | None | Unset):
        min_impressions (int | None | Unset):
        lcp_ms (int | None | Unset):
    """

    enabled: bool | Unset = UNSET
    max_score: int | None | Unset = UNSET
    min_impressions: int | None | Unset = UNSET
    lcp_ms: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        max_score: int | None | Unset
        if isinstance(self.max_score, Unset):
            max_score = UNSET
        else:
            max_score = self.max_score

        min_impressions: int | None | Unset
        if isinstance(self.min_impressions, Unset):
            min_impressions = UNSET
        else:
            min_impressions = self.min_impressions

        lcp_ms: int | None | Unset
        if isinstance(self.lcp_ms, Unset):
            lcp_ms = UNSET
        else:
            lcp_ms = self.lcp_ms

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if max_score is not UNSET:
            field_dict["max_score"] = max_score
        if min_impressions is not UNSET:
            field_dict["min_impressions"] = min_impressions
        if lcp_ms is not UNSET:
            field_dict["lcp_ms"] = lcp_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        def _parse_max_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_score = _parse_max_score(d.pop("max_score", UNSET))

        def _parse_min_impressions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        min_impressions = _parse_min_impressions(d.pop("min_impressions", UNSET))

        def _parse_lcp_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        lcp_ms = _parse_lcp_ms(d.pop("lcp_ms", UNSET))

        ads_quality_score_settings_update = cls(
            enabled=enabled,
            max_score=max_score,
            min_impressions=min_impressions,
            lcp_ms=lcp_ms,
        )

        return ads_quality_score_settings_update
