from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.settle_ads_budget_decision_body_answer import SettleAdsBudgetDecisionBodyAnswer

T = TypeVar("T", bound="SettleAdsBudgetDecisionBody")


@_attrs_define
class SettleAdsBudgetDecisionBody:
    """
    Attributes:
        answer (SettleAdsBudgetDecisionBodyAnswer):
    """

    answer: SettleAdsBudgetDecisionBodyAnswer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answer = self.answer.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answer": answer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        answer = SettleAdsBudgetDecisionBodyAnswer(d.pop("answer"))

        settle_ads_budget_decision_body = cls(
            answer=answer,
        )

        settle_ads_budget_decision_body.additional_properties = d
        return settle_ads_budget_decision_body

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
