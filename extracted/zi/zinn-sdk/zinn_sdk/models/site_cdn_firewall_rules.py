from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.cdn_firewall_rule import CdnFirewallRule


T = TypeVar("T", bound="SiteCdnFirewallRules")


@_attrs_define
class SiteCdnFirewallRules:
    """
    Attributes:
        supported (bool):  Example: True.
        rules (list[CdnFirewallRule]): In evaluation order. The provider's custom-rules phase is terminating — the first
            match decides.
    """

    supported: bool
    rules: list[CdnFirewallRule]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "supported": supported,
                "rules": rules,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_firewall_rule import CdnFirewallRule  # noqa: PLC0415

        d = dict(src_dict)
        supported = d.pop("supported")

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = CdnFirewallRule.from_dict(rules_item_data)

            rules.append(rules_item)

        site_cdn_firewall_rules = cls(
            supported=supported,
            rules=rules,
        )

        site_cdn_firewall_rules.additional_properties = d
        return site_cdn_firewall_rules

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
