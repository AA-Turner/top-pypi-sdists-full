from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_prospecting_plan_groups_item_intent import AdsProspectingPlanGroupsItemIntent
from ..models.ads_prospecting_plan_groups_item_status import AdsProspectingPlanGroupsItemStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_prospecting_plan_groups_item_keywords_item import AdsProspectingPlanGroupsItemKeywordsItem


T = TypeVar("T", bound="AdsProspectingPlanGroupsItem")


@_attrs_define
class AdsProspectingPlanGroupsItem:
    """
    Attributes:
        intent (AdsProspectingPlanGroupsItemIntent):
        name (str):
        status (AdsProspectingPlanGroupsItemStatus):
        reason (str):
        keywords (list[AdsProspectingPlanGroupsItemKeywordsItem]):
        rival (str | Unset):
        headlines (list[str] | Unset):
        descriptions (list[str] | Unset):
    """

    intent: AdsProspectingPlanGroupsItemIntent
    name: str
    status: AdsProspectingPlanGroupsItemStatus
    reason: str
    keywords: list[AdsProspectingPlanGroupsItemKeywordsItem]
    rival: str | Unset = UNSET
    headlines: list[str] | Unset = UNSET
    descriptions: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        intent = self.intent.value

        name = self.name

        status = self.status.value

        reason = self.reason

        keywords = []
        for keywords_item_data in self.keywords:
            keywords_item = keywords_item_data.to_dict()
            keywords.append(keywords_item)

        rival = self.rival

        headlines: list[str] | Unset = UNSET
        if not isinstance(self.headlines, Unset):
            headlines = self.headlines

        descriptions: list[str] | Unset = UNSET
        if not isinstance(self.descriptions, Unset):
            descriptions = self.descriptions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "intent": intent,
                "name": name,
                "status": status,
                "reason": reason,
                "keywords": keywords,
            }
        )
        if rival is not UNSET:
            field_dict["rival"] = rival
        if headlines is not UNSET:
            field_dict["headlines"] = headlines
        if descriptions is not UNSET:
            field_dict["descriptions"] = descriptions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_prospecting_plan_groups_item_keywords_item import AdsProspectingPlanGroupsItemKeywordsItem  # noqa: PLC0415

        d = dict(src_dict)
        intent = AdsProspectingPlanGroupsItemIntent(d.pop("intent"))

        name = d.pop("name")

        status = AdsProspectingPlanGroupsItemStatus(d.pop("status"))

        reason = d.pop("reason")

        keywords = []
        _keywords = d.pop("keywords")
        for keywords_item_data in _keywords:
            keywords_item = AdsProspectingPlanGroupsItemKeywordsItem.from_dict(keywords_item_data)

            keywords.append(keywords_item)

        rival = d.pop("rival", UNSET)

        headlines = cast(list[str], d.pop("headlines", UNSET))

        descriptions = cast(list[str], d.pop("descriptions", UNSET))

        ads_prospecting_plan_groups_item = cls(
            intent=intent,
            name=name,
            status=status,
            reason=reason,
            keywords=keywords,
            rival=rival,
            headlines=headlines,
            descriptions=descriptions,
        )

        ads_prospecting_plan_groups_item.additional_properties = d
        return ads_prospecting_plan_groups_item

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
