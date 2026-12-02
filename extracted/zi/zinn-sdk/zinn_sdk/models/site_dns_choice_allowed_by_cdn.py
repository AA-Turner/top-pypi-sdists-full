from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteDnsChoiceAllowedByCdn")


@_attrs_define
class SiteDnsChoiceAllowedByCdn:
    """The whole CDN→DNS pairing rule, so a create wizard can re-filter its DNS picker on every CDN change without another
    request. Look the chosen CDN vendor up; the `*` key is the answer when no CDN has been chosen, and for any vendor
    not listed.

    Every vendor in `cdn.vendors` has an explicit entry, including the ones that narrow nothing — so a client never has
    to decide whether a missing key means "unrestricted" or "no DNS available", which are different answers and differ
    by exactly the empty list this rule may legitimately return.

    The rule itself: choosing Cloudflare restricts DNS to Cloudflare, because Cloudflare's edge proxies a record in
    place inside its own authoritative zone and a zone hosted elsewhere can never reach it; choosing CloudFront excludes
    ClouDNS, which does not serve the ALIAS/ANAME shape a distribution needs at an apex. This is served rather than
    compiled into a client for the same reason `stacks` is: two copies of a compatibility table drift, and the one that
    drifts lets a customer provision a site that cannot resolve.

        Example:
            {'cloudflare': ['cloudflare'], 'bunnycdn': ['azure_dns', 'cloudflare', 'cloudns', 'desec', 'hetzner_dns'], '*':
                ['azure_dns', 'cloudflare', 'cloudns', 'desec', 'hetzner_dns']}

    """

    additional_properties: dict[str, list[str]] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_dns_choice_allowed_by_cdn = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = cast(list[str], prop_dict)

            additional_properties[prop_name] = additional_property

        site_dns_choice_allowed_by_cdn.additional_properties = additional_properties
        return site_dns_choice_allowed_by_cdn

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> list[str]:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: list[str]) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
