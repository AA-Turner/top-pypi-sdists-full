from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_guard_rule_rule import AdminTrialGuardRuleRule

if TYPE_CHECKING:
    from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef


T = TypeVar("T", bound="AdminTrialGuardReason")


@_attrs_define
class AdminTrialGuardReason:
    """
    Attributes:
        rule (AdminTrialGuardRuleRule):
        text (str): English reason (the console renders its own copy).
        blocks (bool): True when this rule refuses the trial; false = flag only.
        orgs (list[AdminTrialGuardOrgRef]):
    """

    rule: AdminTrialGuardRuleRule
    text: str
    blocks: bool
    orgs: list[AdminTrialGuardOrgRef]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule = self.rule.value

        text = self.text

        blocks = self.blocks

        orgs = []
        for orgs_item_data in self.orgs:
            orgs_item = orgs_item_data.to_dict()
            orgs.append(orgs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule": rule,
                "text": text,
                "blocks": blocks,
                "orgs": orgs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef  # noqa: PLC0415

        d = dict(src_dict)
        rule = AdminTrialGuardRuleRule(d.pop("rule"))

        text = d.pop("text")

        blocks = d.pop("blocks")

        orgs = []
        _orgs = d.pop("orgs")
        for orgs_item_data in _orgs:
            orgs_item = AdminTrialGuardOrgRef.from_dict(orgs_item_data)

            orgs.append(orgs_item)

        admin_trial_guard_reason = cls(
            rule=rule,
            text=text,
            blocks=blocks,
            orgs=orgs,
        )

        admin_trial_guard_reason.additional_properties = d
        return admin_trial_guard_reason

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
