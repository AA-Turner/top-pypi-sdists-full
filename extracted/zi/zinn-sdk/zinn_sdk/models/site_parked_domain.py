from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_parked_domain_status import SiteParkedDomainStatus

if TYPE_CHECKING:
    from ..models.site_parked_domain_dns import SiteParkedDomainDns


T = TypeVar("T", bound="SiteParkedDomain")


@_attrs_define
class SiteParkedDomain:
    """
    Attributes:
        domain (str):  Example: example.org.
        status (SiteParkedDomainStatus): `domain_change` (only ever in the POST reply, never listed): the site was still
            on its preview address behind our CDN and the domain's DNS is not with us, so instead of a refusal the domain
            was ACCEPTED as the site's own address: the site's domain change started (keeping the preview address), waiting
            for `dns` to be set. Its progress is on the domain-change card (`getSiteRenameStatus`).
        detail (str): Why it failed, when it did.
        dns (SiteParkedDomainDns): `status` is `written` (we wrote it), `exists` (a record was already there) or
            `customer` (set `type` `name` -> `value` yourself); `proxied` is true when the record goes through our CDN.
            `held` is `cdn` when our CDN was switched on and the domain's DNS is not with us: the name was taken off the
            site (status `failed`, `detail` the fix) so the server stays closed to everything but the CDN. On a Cloudflare-
            CDN site whose domain's zone is not on Cloudflare yet, `status` is `zone_move` (with `zone`) while the job
            builds the zone; afterwards `nameservers` lists the Cloudflare nameservers and `nameservers_set` says whether we
            set them at the registrar (true) or the customer must (false). On a pull-zone CDN site (BunnyCDN) `status` is
            `cdn_hostname` while the job adds the domain to the site's own CDN zone; afterwards `type` is `CNAME`, `value`
            the CDN hostname (`written`/`exists` when our zone holds the name, `customer` otherwise), `cdn_hostname` is true
            and `https` says whether the CDN certificate issued.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    domain: str
    status: SiteParkedDomainStatus
    detail: str
    dns: SiteParkedDomainDns
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        status = self.status.value

        detail = self.detail

        dns = self.dns.to_dict()

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "status": status,
                "detail": detail,
                "dns": dns,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_parked_domain_dns import SiteParkedDomainDns  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        status = SiteParkedDomainStatus(d.pop("status"))

        detail = d.pop("detail")

        dns = SiteParkedDomainDns.from_dict(d.pop("dns"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        site_parked_domain = cls(
            domain=domain,
            status=status,
            detail=detail,
            dns=dns,
            created_at=created_at,
            updated_at=updated_at,
        )

        site_parked_domain.additional_properties = d
        return site_parked_domain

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
