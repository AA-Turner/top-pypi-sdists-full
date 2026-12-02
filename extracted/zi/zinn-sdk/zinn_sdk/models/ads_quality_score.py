from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_quality_score_strength import AdsQualityScoreStrength
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_quality_finding import AdsQualityFinding
    from ..models.ads_quality_score_reasons_item import AdsQualityScoreReasonsItem


T = TypeVar("T", bound="AdsQualityScore")


@_attrs_define
class AdsQualityScore:
    """Zinn® Ads' own ad strength for an ad the network has not rated yet (the rubric: 15 distinct headlines, 4
    descriptions, the ad group's own keywords in headlines and its top keyword word for word in two descriptions, no
    repetition, length used, exactly one pin — headline 1, the advertiser's domain or brand — and six or more sitelinks
    on the campaign). Only GOOD or EXCELLENT with no `blocked` finding is ever published.

        Attributes:
            strength (AdsQualityScoreStrength):
            points (int):
            max_points (int):
            publishable (bool):
            blocked (list[AdsQualityFinding]):
            reasons (list[AdsQualityScoreReasonsItem]):
            rounds (int | Unset):
            rewritten (bool | Unset):
    """

    strength: AdsQualityScoreStrength
    points: int
    max_points: int
    publishable: bool
    blocked: list[AdsQualityFinding]
    reasons: list[AdsQualityScoreReasonsItem]
    rounds: int | Unset = UNSET
    rewritten: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        strength = self.strength.value

        points = self.points

        max_points = self.max_points

        publishable = self.publishable

        blocked = []
        for blocked_item_data in self.blocked:
            blocked_item = blocked_item_data.to_dict()
            blocked.append(blocked_item)

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        rounds = self.rounds

        rewritten = self.rewritten

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "strength": strength,
                "points": points,
                "max_points": max_points,
                "publishable": publishable,
                "blocked": blocked,
                "reasons": reasons,
            }
        )
        if rounds is not UNSET:
            field_dict["rounds"] = rounds
        if rewritten is not UNSET:
            field_dict["rewritten"] = rewritten

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_quality_finding import AdsQualityFinding  # noqa: PLC0415
        from ..models.ads_quality_score_reasons_item import AdsQualityScoreReasonsItem  # noqa: PLC0415

        d = dict(src_dict)
        strength = AdsQualityScoreStrength(d.pop("strength"))

        points = d.pop("points")

        max_points = d.pop("max_points")

        publishable = d.pop("publishable")

        blocked = []
        _blocked = d.pop("blocked")
        for blocked_item_data in _blocked:
            blocked_item = AdsQualityFinding.from_dict(blocked_item_data)

            blocked.append(blocked_item)

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = AdsQualityScoreReasonsItem.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        rounds = d.pop("rounds", UNSET)

        rewritten = d.pop("rewritten", UNSET)

        ads_quality_score = cls(
            strength=strength,
            points=points,
            max_points=max_points,
            publishable=publishable,
            blocked=blocked,
            reasons=reasons,
            rounds=rounds,
            rewritten=rewritten,
        )

        ads_quality_score.additional_properties = d
        return ads_quality_score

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
