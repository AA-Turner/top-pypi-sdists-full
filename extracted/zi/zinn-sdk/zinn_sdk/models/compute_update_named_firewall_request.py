from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_firewall_rule import ComputeFirewallRule


T = TypeVar("T", bound="ComputeUpdateNamedFirewallRequest")


@_attrs_define
class ComputeUpdateNamedFirewallRequest:
    """Send `name`, `rules` or both. `rules` replaces the whole set.

    Attributes:
        name (str | Unset):
        rules (list[ComputeFirewallRule] | Unset):
    """

    name: str | Unset = UNSET
    rules: list[ComputeFirewallRule] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        rules: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.rules, Unset):
            rules = []
            for rules_item_data in self.rules:
                rules_item = rules_item_data.to_dict()
                rules.append(rules_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if rules is not UNSET:
            field_dict["rules"] = rules

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_firewall_rule import ComputeFirewallRule  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _rules = d.pop("rules", UNSET)
        rules: list[ComputeFirewallRule] | Unset = UNSET
        if _rules is not UNSET:
            rules = []
            for rules_item_data in _rules:
                rules_item = ComputeFirewallRule.from_dict(rules_item_data)

                rules.append(rules_item)

        compute_update_named_firewall_request = cls(
            name=name,
            rules=rules,
        )

        return compute_update_named_firewall_request
