from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_prospecting_plan_negatives_item_class import AdsProspectingPlanNegativesItemClass
from ..models.ads_prospecting_plan_negatives_item_match import AdsProspectingPlanNegativesItemMatch
from ..models.ads_prospecting_plan_negatives_item_status import AdsProspectingPlanNegativesItemStatus

T = TypeVar("T", bound="AdsProspectingPlanNegativesItem")


@_attrs_define
class AdsProspectingPlanNegativesItem:
    """
    Attributes:
        text (str):
        match (AdsProspectingPlanNegativesItemMatch):
        class_ (AdsProspectingPlanNegativesItemClass):
        status (AdsProspectingPlanNegativesItemStatus):
        reasons (list[str]):
    """

    text: str
    match: AdsProspectingPlanNegativesItemMatch
    class_: AdsProspectingPlanNegativesItemClass
    status: AdsProspectingPlanNegativesItemStatus
    reasons: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        match = self.match.value

        class_ = self.class_.value

        status = self.status.value

        reasons = self.reasons

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "match": match,
                "class": class_,
                "status": status,
                "reasons": reasons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        match = AdsProspectingPlanNegativesItemMatch(d.pop("match"))

        class_ = AdsProspectingPlanNegativesItemClass(d.pop("class"))

        status = AdsProspectingPlanNegativesItemStatus(d.pop("status"))

        reasons = cast(list[str], d.pop("reasons"))

        ads_prospecting_plan_negatives_item = cls(
            text=text,
            match=match,
            class_=class_,
            status=status,
            reasons=reasons,
        )

        ads_prospecting_plan_negatives_item.additional_properties = d
        return ads_prospecting_plan_negatives_item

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
