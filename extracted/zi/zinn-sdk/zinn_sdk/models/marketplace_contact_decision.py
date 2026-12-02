from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_contact_decision_action import MarketplaceContactDecisionAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceContactDecision")


@_attrs_define
class MarketplaceContactDecision:
    """
    Attributes:
        action (MarketplaceContactDecisionAction): The rung the ladder chose. There is no rung that refuses to send —
            the hardest action is holding for review, and at high confidence the action is on the ACCOUNT rather than on the
            sentence.
        confidence (int):
        kinds (list[str] | Unset): What was detected, which is what makes the false-positive rate actionable.
        nudge (str | Unset): A message KEY for the inline warning, or empty. Never a sentence.
    """

    action: MarketplaceContactDecisionAction
    confidence: int
    kinds: list[str] | Unset = UNSET
    nudge: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        confidence = self.confidence

        kinds: list[str] | Unset = UNSET
        if not isinstance(self.kinds, Unset):
            kinds = self.kinds

        nudge = self.nudge

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "confidence": confidence,
            }
        )
        if kinds is not UNSET:
            field_dict["kinds"] = kinds
        if nudge is not UNSET:
            field_dict["nudge"] = nudge

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = MarketplaceContactDecisionAction(d.pop("action"))

        confidence = d.pop("confidence")

        kinds = cast(list[str], d.pop("kinds", UNSET))

        nudge = d.pop("nudge", UNSET)

        marketplace_contact_decision = cls(
            action=action,
            confidence=confidence,
            kinds=kinds,
            nudge=nudge,
        )

        marketplace_contact_decision.additional_properties = d
        return marketplace_contact_decision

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
