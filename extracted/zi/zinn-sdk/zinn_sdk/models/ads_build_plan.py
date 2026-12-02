from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsBuildPlan")


@_attrs_define
class AdsBuildPlan:
    """The plan (full reads only): campaigns, ads, dropped_lines, policy, competitors, forecast, assumptions, tracking,
    extensions, unallocated_minor. NEGPLAN: each campaign's `negatives` are the negatives it starts with, every one
    replayed against the plan's own keywords; `starter_negatives` lists them as `{text, class, narrowed_from}`
    (`narrowed_from` names the broad word a narrow phrase replaced because the word would have blocked one of the
    campaign's keywords). za-251: `free` is `{offers_free, free_searches: allowed|blocked}`, the review's "Free
    searches" line. za-26: `ai` is `{model, funding}` — who paid for the writing (`byo` the organisation's own key,
    `credits` Zinn® AI credits, `included` the free allowance). za-328: each ad (`ads[lang][set]`) carries `offer`
    `{kinds, line, refused}` — the offer the page or brief makes (`trial` · `noCard` · `moneyBack`), the ONE unpinned
    headline that leads with it, and `refused` = `""` | offerMissing | offerRepeated | offerTooLong (a refused ad is not
    `launchable`; its campaign is `skipped` offerMissing).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_build_plan = cls()

        ads_build_plan.additional_properties = d
        return ads_build_plan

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
