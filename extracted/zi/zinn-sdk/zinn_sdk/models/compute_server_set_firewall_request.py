from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_firewall_rule import ComputeFirewallRule


T = TypeVar("T", bound="ComputeServerSetFirewallRequest")


@_attrs_define
class ComputeServerSetFirewallRequest:
    """⛔ **Whole-set replacement, never add or remove.** The provider's write is atomic, and a per-rule surface layered
    over an atomic replace is how two people editing at once silently discard each other's rule while both requests
    report success.

    ⛔⛔ **This can lock a customer out of their own machine.** A set with no inbound SSH is applied exactly as asked; the
    out-of-band console is the way back in.

        Attributes:
            rules (list[ComputeFirewallRule]):
    """

    rules: list[ComputeFirewallRule]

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
        from ..models.compute_firewall_rule import ComputeFirewallRule  # noqa: PLC0415

        d = dict(src_dict)
        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = ComputeFirewallRule.from_dict(rules_item_data)

            rules.append(rules_item)

        compute_server_set_firewall_request = cls(
            rules=rules,
        )

        return compute_server_set_firewall_request
