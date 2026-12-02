from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_qs_limit import AdsQsLimit


T = TypeVar("T", bound="AdsQualityScoreSettings")


@_attrs_define
class AdsQualityScoreSettings:
    """
    Attributes:
        enabled (bool): The fixer's on/off switch (recommended on).
        max_score (AdsQsLimit):
        min_impressions (AdsQsLimit):
        lcp_ms (AdsQsLimit):
    """

    enabled: bool
    max_score: AdsQsLimit
    min_impressions: AdsQsLimit
    lcp_ms: AdsQsLimit
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        max_score = self.max_score.to_dict()

        min_impressions = self.min_impressions.to_dict()

        lcp_ms = self.lcp_ms.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "max_score": max_score,
                "min_impressions": min_impressions,
                "lcp_ms": lcp_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_qs_limit import AdsQsLimit  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        max_score = AdsQsLimit.from_dict(d.pop("max_score"))

        min_impressions = AdsQsLimit.from_dict(d.pop("min_impressions"))

        lcp_ms = AdsQsLimit.from_dict(d.pop("lcp_ms"))

        ads_quality_score_settings = cls(
            enabled=enabled,
            max_score=max_score,
            min_impressions=min_impressions,
            lcp_ms=lcp_ms,
        )

        ads_quality_score_settings.additional_properties = d
        return ads_quality_score_settings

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
