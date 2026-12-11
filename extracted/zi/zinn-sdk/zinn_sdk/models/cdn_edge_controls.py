from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CdnEdgeControls")


@_attrs_define
class CdnEdgeControls:
    """⚖️ **Owner ruling 2026-08-27: hide what the line cannot use** — *"no dead controls anywhere"*. Each flag names a
    **card**, not an endpoint, deliberately: the endpoints already answered `supported: false` or `404` politely, and
    the customer went on staring at eleven cards. A polite refusal is not the same control as a card that is not on the
    page.

        Attributes:
            tier_picker (bool): The off/free/premium/BYO picker. Only where we own the edge.
            zone_settings (bool): Cloudflare zone settings — cache level, development mode, Always Online, the edge-to-
                origin TLS mode, Brotli. A Cloudflare vocabulary with no equivalent behind a resold package's edge.
            zone_rules (bool): Cloudflare security level, firewall rules and page rules.
            edge_optimisation (bool): The hosting vendor's page-rewriting optimisations. Vendor-edge sites only — there is
                no platform equivalent, so a fleet site rendering this card would get one that `404`s.
            edge_security_headers (bool): Response headers set at the vendor's edge. Vendor-edge sites only.
            traffic_stats (bool): Requests and bytes served from the edge, whoever's edge it is.
            server_cache (bool): The vendor's server-side cache and its purge. Vendor-edge sites only.
            prefix_purge (bool): "Clear a section" (purge by path prefix). True only when the site's CDN network can purge
                by path; a network that cannot refuses with `refusal.edge.prefixPurgeUnsupported`, so the card is not shown
                there.
    """

    tier_picker: bool
    zone_settings: bool
    zone_rules: bool
    edge_optimisation: bool
    edge_security_headers: bool
    traffic_stats: bool
    server_cache: bool
    prefix_purge: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier_picker = self.tier_picker

        zone_settings = self.zone_settings

        zone_rules = self.zone_rules

        edge_optimisation = self.edge_optimisation

        edge_security_headers = self.edge_security_headers

        traffic_stats = self.traffic_stats

        server_cache = self.server_cache

        prefix_purge = self.prefix_purge

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier_picker": tier_picker,
                "zone_settings": zone_settings,
                "zone_rules": zone_rules,
                "edge_optimisation": edge_optimisation,
                "edge_security_headers": edge_security_headers,
                "traffic_stats": traffic_stats,
                "server_cache": server_cache,
                "prefix_purge": prefix_purge,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier_picker = d.pop("tier_picker")

        zone_settings = d.pop("zone_settings")

        zone_rules = d.pop("zone_rules")

        edge_optimisation = d.pop("edge_optimisation")

        edge_security_headers = d.pop("edge_security_headers")

        traffic_stats = d.pop("traffic_stats")

        server_cache = d.pop("server_cache")

        prefix_purge = d.pop("prefix_purge")

        cdn_edge_controls = cls(
            tier_picker=tier_picker,
            zone_settings=zone_settings,
            zone_rules=zone_rules,
            edge_optimisation=edge_optimisation,
            edge_security_headers=edge_security_headers,
            traffic_stats=traffic_stats,
            server_cache=server_cache,
            prefix_purge=prefix_purge,
        )

        cdn_edge_controls.additional_properties = d
        return cdn_edge_controls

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
