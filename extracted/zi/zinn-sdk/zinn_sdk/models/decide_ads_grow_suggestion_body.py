from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.decide_ads_grow_suggestion_body_decision import DecideAdsGrowSuggestionBodyDecision

T = TypeVar("T", bound="DecideAdsGrowSuggestionBody")


@_attrs_define
class DecideAdsGrowSuggestionBody:
    """
    Attributes:
        decision (DecideAdsGrowSuggestionBodyDecision):
    """

    decision: DecideAdsGrowSuggestionBodyDecision
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        decision = self.decision.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "decision": decision,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        decision = DecideAdsGrowSuggestionBodyDecision(d.pop("decision"))

        decide_ads_grow_suggestion_body = cls(
            decision=decision,
        )

        decide_ads_grow_suggestion_body.additional_properties = d
        return decide_ads_grow_suggestion_body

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
