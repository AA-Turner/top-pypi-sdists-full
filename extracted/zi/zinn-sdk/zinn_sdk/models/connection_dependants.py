from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connection_dependants_blockers_item import ConnectionDependantsBlockersItem

if TYPE_CHECKING:
    from ..models.connection_dependant_site import ConnectionDependantSite
    from ..models.connection_dependants_domains_item import ConnectionDependantsDomainsItem
    from ..models.connection_dependants_panels_item import ConnectionDependantsPanelsItem


T = TypeVar("T", bound="ConnectionDependants")


@_attrs_define
class ConnectionDependants:
    """What disconnecting a connected account would affect (P4-091). No list is capped.

    Attributes:
        total (int):
        blocked (bool): True when the disconnect is refused even with `confirm=true`.
        blockers (list[ConnectionDependantsBlockersItem]):
        cdn_sites (list[ConnectionDependantSite]): Sites whose CDN runs on this account (mainstream lines drop to no
            CDN).
        edge_sites (list[ConnectionDependantSite]): Edge-hosted sites deploying through this account.
        repo_sites (list[ConnectionDependantSite]): Sites deploying from a repository on this account.
        dns_sites (list[ConnectionDependantSite]): Sites served from this DNS account (refuses the disconnect).
        domains (list[ConnectionDependantsDomainsItem]): Registrar domains mirrored from this account (removed from the
            list).
        panels (list[ConnectionDependantsPanelsItem]): Hosting panels using this credential (refuses the disconnect).
    """

    total: int
    blocked: bool
    blockers: list[ConnectionDependantsBlockersItem]
    cdn_sites: list[ConnectionDependantSite]
    edge_sites: list[ConnectionDependantSite]
    repo_sites: list[ConnectionDependantSite]
    dns_sites: list[ConnectionDependantSite]
    domains: list[ConnectionDependantsDomainsItem]
    panels: list[ConnectionDependantsPanelsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        blocked = self.blocked

        blockers = []
        for blockers_item_data in self.blockers:
            blockers_item = blockers_item_data.value
            blockers.append(blockers_item)

        cdn_sites = []
        for cdn_sites_item_data in self.cdn_sites:
            cdn_sites_item = cdn_sites_item_data.to_dict()
            cdn_sites.append(cdn_sites_item)

        edge_sites = []
        for edge_sites_item_data in self.edge_sites:
            edge_sites_item = edge_sites_item_data.to_dict()
            edge_sites.append(edge_sites_item)

        repo_sites = []
        for repo_sites_item_data in self.repo_sites:
            repo_sites_item = repo_sites_item_data.to_dict()
            repo_sites.append(repo_sites_item)

        dns_sites = []
        for dns_sites_item_data in self.dns_sites:
            dns_sites_item = dns_sites_item_data.to_dict()
            dns_sites.append(dns_sites_item)

        domains = []
        for domains_item_data in self.domains:
            domains_item = domains_item_data.to_dict()
            domains.append(domains_item)

        panels = []
        for panels_item_data in self.panels:
            panels_item = panels_item_data.to_dict()
            panels.append(panels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "blocked": blocked,
                "blockers": blockers,
                "cdn_sites": cdn_sites,
                "edge_sites": edge_sites,
                "repo_sites": repo_sites,
                "dns_sites": dns_sites,
                "domains": domains,
                "panels": panels,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connection_dependant_site import ConnectionDependantSite  # noqa: PLC0415
        from ..models.connection_dependants_domains_item import ConnectionDependantsDomainsItem  # noqa: PLC0415
        from ..models.connection_dependants_panels_item import ConnectionDependantsPanelsItem  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        blocked = d.pop("blocked")

        blockers = []
        _blockers = d.pop("blockers")
        for blockers_item_data in _blockers:
            blockers_item = ConnectionDependantsBlockersItem(blockers_item_data)

            blockers.append(blockers_item)

        cdn_sites = []
        _cdn_sites = d.pop("cdn_sites")
        for cdn_sites_item_data in _cdn_sites:
            cdn_sites_item = ConnectionDependantSite.from_dict(cdn_sites_item_data)

            cdn_sites.append(cdn_sites_item)

        edge_sites = []
        _edge_sites = d.pop("edge_sites")
        for edge_sites_item_data in _edge_sites:
            edge_sites_item = ConnectionDependantSite.from_dict(edge_sites_item_data)

            edge_sites.append(edge_sites_item)

        repo_sites = []
        _repo_sites = d.pop("repo_sites")
        for repo_sites_item_data in _repo_sites:
            repo_sites_item = ConnectionDependantSite.from_dict(repo_sites_item_data)

            repo_sites.append(repo_sites_item)

        dns_sites = []
        _dns_sites = d.pop("dns_sites")
        for dns_sites_item_data in _dns_sites:
            dns_sites_item = ConnectionDependantSite.from_dict(dns_sites_item_data)

            dns_sites.append(dns_sites_item)

        domains = []
        _domains = d.pop("domains")
        for domains_item_data in _domains:
            domains_item = ConnectionDependantsDomainsItem.from_dict(domains_item_data)

            domains.append(domains_item)

        panels = []
        _panels = d.pop("panels")
        for panels_item_data in _panels:
            panels_item = ConnectionDependantsPanelsItem.from_dict(panels_item_data)

            panels.append(panels_item)

        connection_dependants = cls(
            total=total,
            blocked=blocked,
            blockers=blockers,
            cdn_sites=cdn_sites,
            edge_sites=edge_sites,
            repo_sites=repo_sites,
            dns_sites=dns_sites,
            domains=domains,
            panels=panels,
        )

        connection_dependants.additional_properties = d
        return connection_dependants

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
