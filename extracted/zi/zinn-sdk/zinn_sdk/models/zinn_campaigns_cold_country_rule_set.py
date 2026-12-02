from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_campaigns_cold_country_rule_set_rule import ZinnCampaignsColdCountryRuleSetRule
from ..types import UNSET, Unset

T = TypeVar("T", bound="ZinnCampaignsColdCountryRuleSet")


@_attrs_define
class ZinnCampaignsColdCountryRuleSet:
    """
    Attributes:
        rule (ZinnCampaignsColdCountryRuleSetRule):
        basis (str | Unset):
    """

    rule: ZinnCampaignsColdCountryRuleSetRule
    basis: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule = self.rule.value

        basis = self.basis

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule": rule,
            }
        )
        if basis is not UNSET:
            field_dict["basis"] = basis

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rule = ZinnCampaignsColdCountryRuleSetRule(d.pop("rule"))

        basis = d.pop("basis", UNSET)

        zinn_campaigns_cold_country_rule_set = cls(
            rule=rule,
            basis=basis,
        )

        zinn_campaigns_cold_country_rule_set.additional_properties = d
        return zinn_campaigns_cold_country_rule_set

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
