from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_guard_rule_rule import AdminTrialGuardRuleRule

T = TypeVar("T", bound="AdminTrialGuardRule")


@_attrs_define
class AdminTrialGuardRule:
    """
    Attributes:
        rule (AdminTrialGuardRuleRule):
        text (str): English reason (the console renders its own copy).
        blocks (bool): True when this rule refuses the trial; false = flag only.
    """

    rule: AdminTrialGuardRuleRule
    text: str
    blocks: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule = self.rule.value

        text = self.text

        blocks = self.blocks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule": rule,
                "text": text,
                "blocks": blocks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rule = AdminTrialGuardRuleRule(d.pop("rule"))

        text = d.pop("text")

        blocks = d.pop("blocks")

        admin_trial_guard_rule = cls(
            rule=rule,
            text=text,
            blocks=blocks,
        )

        admin_trial_guard_rule.additional_properties = d
        return admin_trial_guard_rule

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
