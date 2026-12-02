from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_firewall_rule_direction import ComputeFirewallRuleDirection
from ..models.compute_firewall_rule_protocol import ComputeFirewallRuleProtocol

T = TypeVar("T", bound="ComputeFirewallRule")


@_attrs_define
class ComputeFirewallRule:
    """One inbound or outbound rule.

    ⛔ `sources` is a list of CIDRs, never one string. A rule permitting a single address and one permitting the whole
    internet differ only in that field, and a client that joined them for display would make `0.0.0.0/0` look like a
    typo.

        Attributes:
            direction (ComputeFirewallRuleDirection): Whether the rule governs traffic arriving or leaving.
            protocol (ComputeFirewallRuleProtocol): The protocol the rule matches.
            port (str): A port or range (`"22"`, `"8000-9000"`). ⛔ Blank is valid and meaningful — ICMP, ESP and GRE have no
                ports, and sending one for them is a provider error rather than a harmless extra.
            sources (list[str]): The CIDRs the rule applies to.
            description (str): What the rule is for
    """

    direction: ComputeFirewallRuleDirection
    protocol: ComputeFirewallRuleProtocol
    port: str
    sources: list[str]
    description: str

    def to_dict(self) -> dict[str, Any]:
        direction = self.direction.value

        protocol = self.protocol.value

        port = self.port

        sources = self.sources

        description = self.description

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "direction": direction,
                "protocol": protocol,
                "port": port,
                "sources": sources,
                "description": description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        direction = ComputeFirewallRuleDirection(d.pop("direction"))

        protocol = ComputeFirewallRuleProtocol(d.pop("protocol"))

        port = d.pop("port")

        sources = cast(list[str], d.pop("sources"))

        description = d.pop("description")

        compute_firewall_rule = cls(
            direction=direction,
            protocol=protocol,
            port=port,
            sources=sources,
            description=description,
        )

        return compute_firewall_rule
