from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_firewall_action import CdnFirewallAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnFirewallRulesUpdateRulesItem")


@_attrs_define
class SiteCdnFirewallRulesUpdateRulesItem:
    """
    Attributes:
        action (CdnFirewallAction): What the rule does. Narrower than the provider's own list on purpose: `skip` is
            omitted, because a skip rule ahead of a block silently disables it and a bypass is not something to offer from a
            form whose ordering a customer drags. Example: block.
        expression (str):
        key (str | Unset):
        description (str | Unset):
        enabled (bool | Unset):  Default: True.
    """

    action: CdnFirewallAction
    expression: str
    key: str | Unset = UNSET
    description: str | Unset = UNSET
    enabled: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        expression = self.expression

        key = self.key

        description = self.description

        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "expression": expression,
            }
        )
        if key is not UNSET:
            field_dict["key"] = key
        if description is not UNSET:
            field_dict["description"] = description
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = CdnFirewallAction(d.pop("action"))

        expression = d.pop("expression")

        key = d.pop("key", UNSET)

        description = d.pop("description", UNSET)

        enabled = d.pop("enabled", UNSET)

        site_cdn_firewall_rules_update_rules_item = cls(
            action=action,
            expression=expression,
            key=key,
            description=description,
            enabled=enabled,
        )

        return site_cdn_firewall_rules_update_rules_item
