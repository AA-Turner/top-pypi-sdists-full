from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_dns_choice_refused_by_cdn_additional_property import SiteDnsChoiceRefusedByCdnAdditionalProperty


T = TypeVar("T", bound="SiteDnsChoiceRefusedByCdn")


@_attrs_define
class SiteDnsChoiceRefusedByCdn:
    """The complement of `allowed_by_cdn`, with the reason: for each offered CDN vendor, every DNS provider (free pool and
    paid upgrades) it cannot work with, mapped to a reason code the client renders in its own language. A picker shows
    every DNS provider and disables these with the reason (DAY-0900, "every DNS option"), rather than hiding them.
    `cdn_runs_dns`: the CDN is the authoritative zone itself (Cloudflare); `incompatible`: a named vendor pair that
    cannot work; `no_apex`: the bare domain could not resolve through that DNS.

        Example:
            {'cloudflare': {'hetzner_dns': 'cdn_runs_dns', 'route53': 'cdn_runs_dns'}, 'gcore': {'hetzner_dns': 'no_apex'},
                '*': ['azure_dns', 'cloudflare', 'cloudns', 'desec', 'hetzner_dns']}

    """

    additional_properties: dict[str, SiteDnsChoiceRefusedByCdnAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_dns_choice_refused_by_cdn_additional_property import (
            SiteDnsChoiceRefusedByCdnAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        site_dns_choice_refused_by_cdn = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = SiteDnsChoiceRefusedByCdnAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        site_dns_choice_refused_by_cdn.additional_properties = additional_properties
        return site_dns_choice_refused_by_cdn

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> SiteDnsChoiceRefusedByCdnAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: SiteDnsChoiceRefusedByCdnAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
