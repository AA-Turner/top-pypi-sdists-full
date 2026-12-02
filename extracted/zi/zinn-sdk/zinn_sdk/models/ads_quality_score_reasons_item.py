from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsQualityScoreReasonsItem")


@_attrs_define
class AdsQualityScoreReasonsItem:
    """`fewHeadlines`, `fewDescriptions`, `repetitive`, `keywordsMissing`, `keywordsUnknown`, `keywordsAreCompetitors`,
    `keywordsNotInDescriptions`, `shortLines`, `overPinned`, `fewSitelinks` — with `have` / `want` where they apply;
    `singlePin` (a position holding ONE pinned asset, `positions`: Google held every such ad at AVERAGE or below) and
    `popularKeywordsMissing` (none of the group's most searched `keywords` in a headline; `share` = impressions the
    headlines cover) — ADSTRENGTH1, docs/1006 §50; `headlineKeywordCoverage` and `descriptionKeywordCoverage` (the
    share, in percent, of the group's own keywords the free headlines / the descriptions carry, `have` under `want`,
    with the missing `keywords`, most searched first: Google held such ads below GOOD) — ADSTRENGTH3.

        Attributes:
            code (str):
            have (int | Unset):
            want (int | Unset):
            positions (list[str] | Unset):
            keywords (list[str] | Unset):
            share (float | Unset):
    """

    code: str
    have: int | Unset = UNSET
    want: int | Unset = UNSET
    positions: list[str] | Unset = UNSET
    keywords: list[str] | Unset = UNSET
    share: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        have = self.have

        want = self.want

        positions: list[str] | Unset = UNSET
        if not isinstance(self.positions, Unset):
            positions = self.positions

        keywords: list[str] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = self.keywords

        share = self.share

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
            }
        )
        if have is not UNSET:
            field_dict["have"] = have
        if want is not UNSET:
            field_dict["want"] = want
        if positions is not UNSET:
            field_dict["positions"] = positions
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if share is not UNSET:
            field_dict["share"] = share

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        have = d.pop("have", UNSET)

        want = d.pop("want", UNSET)

        positions = cast(list[str], d.pop("positions", UNSET))

        keywords = cast(list[str], d.pop("keywords", UNSET))

        share = d.pop("share", UNSET)

        ads_quality_score_reasons_item = cls(
            code=code,
            have=have,
            want=want,
            positions=positions,
            keywords=keywords,
            share=share,
        )

        ads_quality_score_reasons_item.additional_properties = d
        return ads_quality_score_reasons_item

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
