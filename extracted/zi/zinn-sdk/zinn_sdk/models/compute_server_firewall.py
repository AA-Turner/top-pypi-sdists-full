from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_server_firewall_directions_item import ComputeServerFirewallDirectionsItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_firewall_rule import ComputeFirewallRule
    from ..models.compute_server_named_firewall_ref import ComputeServerNamedFirewallRef


T = TypeVar("T", bound="ComputeServerFirewall")


@_attrs_define
class ComputeServerFirewall:
    """The network filter in front of a machine.

    ⛔⛔ **`attached: false` and `rules: []` are OPPOSITE facts and both look empty.** A machine with a firewall and no
    rules is fully exposed and we can act on it; a machine with no firewall at all is equally exposed and there is
    nothing to edit. Say "no firewall is protecting this machine" for the second — a warning — rather than "0 rules",
    which reads like a clean slate.

        Attributes:
            id (str): The provider's firewall id, or `""` when none.
            name (str): Its name at the provider, or `""`.
            attached (bool): Whether a firewall resource is actually applied to this machine.
            rules (list[ComputeFirewallRule]):
            directions (list[ComputeServerFirewallDirectionsItem]): The rule directions this machine's firewall can filter,
                set by its provider's driver. `["in"]` means the firewall filters incoming traffic only: offer no outgoing rule,
                because a save holding one is refused. Present whether or not a firewall is attached yet.
            named_firewall (ComputeServerNamedFirewallRef | None | Unset): The named firewall this machine follows
                (`listComputeNamedFirewalls`), or `null`. Editing this machine's own rules stops it following one.
    """

    id: str
    name: str
    attached: bool
    rules: list[ComputeFirewallRule]
    directions: list[ComputeServerFirewallDirectionsItem]
    named_firewall: ComputeServerNamedFirewallRef | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_server_named_firewall_ref import ComputeServerNamedFirewallRef  # noqa: PLC0415

        id = self.id

        name = self.name

        attached = self.attached

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        directions = []
        for directions_item_data in self.directions:
            directions_item = directions_item_data.value
            directions.append(directions_item)

        named_firewall: dict[str, Any] | None | Unset
        if isinstance(self.named_firewall, Unset):
            named_firewall = UNSET
        elif isinstance(self.named_firewall, ComputeServerNamedFirewallRef):
            named_firewall = self.named_firewall.to_dict()
        else:
            named_firewall = self.named_firewall

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "attached": attached,
                "rules": rules,
                "directions": directions,
            }
        )
        if named_firewall is not UNSET:
            field_dict["named_firewall"] = named_firewall

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_firewall_rule import ComputeFirewallRule  # noqa: PLC0415
        from ..models.compute_server_named_firewall_ref import ComputeServerNamedFirewallRef  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        attached = d.pop("attached")

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = ComputeFirewallRule.from_dict(rules_item_data)

            rules.append(rules_item)

        directions = []
        _directions = d.pop("directions")
        for directions_item_data in _directions:
            directions_item = ComputeServerFirewallDirectionsItem(directions_item_data)

            directions.append(directions_item)

        def _parse_named_firewall(data: object) -> ComputeServerNamedFirewallRef | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                named_firewall_type_0 = ComputeServerNamedFirewallRef.from_dict(data)

                return named_firewall_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerNamedFirewallRef | None | Unset, data)

        named_firewall = _parse_named_firewall(d.pop("named_firewall", UNSET))

        compute_server_firewall = cls(
            id=id,
            name=name,
            attached=attached,
            rules=rules,
            directions=directions,
            named_firewall=named_firewall,
        )

        return compute_server_firewall
