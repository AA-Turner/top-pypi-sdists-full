from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsBriefPlanPreview")


@_attrs_define
class AdsBriefPlanPreview:
    """`campaigns` (name, countries, language, daily_budget_micros, keywords, keyword_count, ad_groups, and
    `headlines`/`descriptions` or, on X, `tweets`), `daily_budget_micros`, `campaign_count`, `requests`, and `skipped`
    (ADBRAND: each campaign the plan cannot launch: `name`, `skipped` = noBudget | adIncomplete | adBelowGood |
    offerMissing (za-328), `guards` [{code, part}] and `reasons` [{code, have, want}], so an empty plan says why).

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_brief_plan_preview = cls()

        ads_brief_plan_preview.additional_properties = d
        return ads_brief_plan_preview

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
