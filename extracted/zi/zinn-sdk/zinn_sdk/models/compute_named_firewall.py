from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_firewall_rule import ComputeFirewallRule
    from ..models.compute_named_firewall_follower import ComputeNamedFirewallFollower


T = TypeVar("T", bound="ComputeNamedFirewall")


@_attrs_define
class ComputeNamedFirewall:
    """A named, reusable rule set that machines follow.

    Attributes:
        id (str):
        org_id (str):
        name (str):
        rules (list[ComputeFirewallRule]):
        servers (list[ComputeNamedFirewallFollower]):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: str
    org_id: str
    name: str
    rules: list[ComputeFirewallRule]
    servers: list[ComputeNamedFirewallFollower]
    created_at: datetime.datetime
    updated_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org_id = self.org_id

        name = self.name

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        servers = []
        for servers_item_data in self.servers:
            servers_item = servers_item_data.to_dict()
            servers.append(servers_item)

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "rules": rules,
                "servers": servers,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_firewall_rule import ComputeFirewallRule  # noqa: PLC0415
        from ..models.compute_named_firewall_follower import ComputeNamedFirewallFollower  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        org_id = d.pop("org_id")

        name = d.pop("name")

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = ComputeFirewallRule.from_dict(rules_item_data)

            rules.append(rules_item)

        servers = []
        _servers = d.pop("servers")
        for servers_item_data in _servers:
            servers_item = ComputeNamedFirewallFollower.from_dict(servers_item_data)

            servers.append(servers_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        compute_named_firewall = cls(
            id=id,
            org_id=org_id,
            name=name,
            rules=rules,
            servers=servers,
            created_at=created_at,
            updated_at=updated_at,
        )

        return compute_named_firewall
