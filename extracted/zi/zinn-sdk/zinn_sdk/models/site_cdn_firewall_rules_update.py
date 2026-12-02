from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_cdn_firewall_rules_update_rules_item import SiteCdnFirewallRulesUpdateRulesItem


T = TypeVar("T", bound="SiteCdnFirewallRulesUpdate")


@_attrs_define
class SiteCdnFirewallRulesUpdate:
    """The complete ordered rule set. The write is convergent: the provider is made to match exactly, including removing
    what is gone, so a client that sends a subset of what it was shown deletes the rest.

        Attributes:
            rules (list[SiteCdnFirewallRulesUpdateRulesItem]):
    """

    rules: list[SiteCdnFirewallRulesUpdateRulesItem]

    def to_dict(self) -> dict[str, Any]:
        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "rules": rules,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_firewall_rules_update_rules_item import SiteCdnFirewallRulesUpdateRulesItem  # noqa: PLC0415

        d = dict(src_dict)
        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = SiteCdnFirewallRulesUpdateRulesItem.from_dict(rules_item_data)

            rules.append(rules_item)

        site_cdn_firewall_rules_update = cls(
            rules=rules,
        )

        return site_cdn_firewall_rules_update
