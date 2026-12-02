from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cdn_firewall_action import CdnFirewallAction

T = TypeVar("T", bound="CdnFirewallRule")


@_attrs_define
class CdnFirewallRule:
    """One custom edge firewall rule.

    Attributes:
        key (str): A stable identifier. Rules created here carry a `zinn-managed-` prefix; a rule written in the
            provider's own dashboard carries whatever it has, or its provider id. Plain ASCII, because it round-trips
            through the provider's API and exports. Example: zinn-managed-1.
        action (CdnFirewallAction): What the rule does. Narrower than the provider's own list on purpose: `skip` is
            omitted, because a skip rule ahead of a block silently disables it and a bypass is not something to offer from a
            form whose ordering a customer drags. Example: block.
        expression (str): The provider's own matching syntax, passed through unchanged. A neutral matching language
            every adapter half-implemented would be a rule that silently matches nothing. Example: (ip.geoip.country eq
            "RU").
        description (str):  Example: Block Russia.
        enabled (bool):  Example: True.
        foreign (bool): `true` when the rule was written outside this dashboard. It changes the copy, not the permission
            — it is the customer's provider account and they may edit anything. Example: False.
    """

    key: str
    action: CdnFirewallAction
    expression: str
    description: str
    enabled: bool
    foreign: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        action = self.action.value

        expression = self.expression

        description = self.description

        enabled = self.enabled

        foreign = self.foreign

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "action": action,
                "expression": expression,
                "description": description,
                "enabled": enabled,
                "foreign": foreign,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        action = CdnFirewallAction(d.pop("action"))

        expression = d.pop("expression")

        description = d.pop("description")

        enabled = d.pop("enabled")

        foreign = d.pop("foreign")

        cdn_firewall_rule = cls(
            key=key,
            action=action,
            expression=expression,
            description=description,
            enabled=enabled,
            foreign=foreign,
        )

        cdn_firewall_rule.additional_properties = d
        return cdn_firewall_rule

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
