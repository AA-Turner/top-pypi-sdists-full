from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteParkedDomainDns")


@_attrs_define
class SiteParkedDomainDns:
    """`status` is `written` (we wrote it), `exists` (a record was already there) or `customer` (set `type` `name` ->
    `value` yourself); `proxied` is true when the record goes through our CDN. `held` is `cdn` when our CDN was switched
    on and the domain's DNS is not with us: the name was taken off the site (status `failed`, `detail` the fix) so the
    server stays closed to everything but the CDN. On a Cloudflare-CDN site whose domain's zone is not on Cloudflare
    yet, `status` is `zone_move` (with `zone`) while the job builds the zone; afterwards `nameservers` lists the
    Cloudflare nameservers and `nameservers_set` says whether we set them at the registrar (true) or the customer must
    (false). On a pull-zone CDN site (BunnyCDN) `status` is `cdn_hostname` while the job adds the domain to the site's
    own CDN zone; afterwards `type` is `CNAME`, `value` the CDN hostname (`written`/`exists` when our zone holds the
    name, `customer` otherwise), `cdn_hostname` is true and `https` says whether the CDN certificate issued.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_parked_domain_dns = cls()

        site_parked_domain_dns.additional_properties = d
        return site_parked_domain_dns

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
