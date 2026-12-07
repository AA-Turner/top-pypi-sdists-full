from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_canonical_host_apex_delivery import SiteCanonicalHostApexDelivery
from ..models.site_canonical_host_canonical_host import SiteCanonicalHostCanonicalHost

T = TypeVar("T", bound="SiteCanonicalHost")


@_attrs_define
class SiteCanonicalHost:
    """
    Attributes:
        canonical_host (SiteCanonicalHostCanonicalHost):
        www_choice_applies (bool): `false` when the site's primary domain is a deeper subdomain
            (`shop.blog.example.com`), which has no www counterpart. Then `serves_on` is that hostname, `redirects_from` is
            `null`, `certificate_hosts` is that one name, and a PATCH is refused with
            `refusal.cdnCommerce.canonicalHostDeepSubdomain`: HTTPS on such a site follows the zone of the domain it belongs
            to.
        force_https (bool): Redirect http to https at the edge. Defaults to true on every new site.
        serves_on (str): The hostname that actually serves.
        redirects_from (None | str): The hostname that permanently redirects to `serves_on`; `null` when
            `www_choice_applies` is `false`.
        redirect_status (int): Always 301. A 302 tells search engines to keep indexing the alias, which leaves the
            duplicate-content problem unsolved while looking correct in a browser.
        certificate_hosts (list[str]): **Both** hostnames, always. TLS is negotiated on the name being redirected from,
            so a certificate covering only `serves_on` puts a security interstitial in front of the alias and the visitor
            never reaches the redirect.
        apex_delivery (SiteCanonicalHostApexDelivery): How the zone apex is made to resolve. A bare apex cannot be a
            `CNAME`, so on a pull-zone CDN it resolves only through CNAME-flattening/ALIAS at the DNS provider, or through
            A/AAAA records to the CDN's published anycast edge addresses. `native` means the CDN is itself the authoritative
            zone, so there is no separate problem to solve.

            Reported for **both** canonical choices, not only when the apex is canonical: a 301 has to be served by
            something, so an apex that cannot resolve breaks the redirect too and the visitor gets `NXDOMAIN`.
        apex_deliverable (bool): `false` when neither mechanism is available for this CDN/DNS pairing. The combination
            is refused rather than accepted, because the alternative provisions cleanly, reports healthy, and cannot be
            reached at the name most visitors type.
    """

    canonical_host: SiteCanonicalHostCanonicalHost
    www_choice_applies: bool
    force_https: bool
    serves_on: str
    redirects_from: None | str
    redirect_status: int
    certificate_hosts: list[str]
    apex_delivery: SiteCanonicalHostApexDelivery
    apex_deliverable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        canonical_host = self.canonical_host.value

        www_choice_applies = self.www_choice_applies

        force_https = self.force_https

        serves_on = self.serves_on

        redirects_from: None | str
        redirects_from = self.redirects_from

        redirect_status = self.redirect_status

        certificate_hosts = self.certificate_hosts

        apex_delivery = self.apex_delivery.value

        apex_deliverable = self.apex_deliverable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "canonical_host": canonical_host,
                "www_choice_applies": www_choice_applies,
                "force_https": force_https,
                "serves_on": serves_on,
                "redirects_from": redirects_from,
                "redirect_status": redirect_status,
                "certificate_hosts": certificate_hosts,
                "apex_delivery": apex_delivery,
                "apex_deliverable": apex_deliverable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        canonical_host = SiteCanonicalHostCanonicalHost(d.pop("canonical_host"))

        www_choice_applies = d.pop("www_choice_applies")

        force_https = d.pop("force_https")

        serves_on = d.pop("serves_on")

        def _parse_redirects_from(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        redirects_from = _parse_redirects_from(d.pop("redirects_from"))

        redirect_status = d.pop("redirect_status")

        certificate_hosts = cast(list[str], d.pop("certificate_hosts"))

        apex_delivery = SiteCanonicalHostApexDelivery(d.pop("apex_delivery"))

        apex_deliverable = d.pop("apex_deliverable")

        site_canonical_host = cls(
            canonical_host=canonical_host,
            www_choice_applies=www_choice_applies,
            force_https=force_https,
            serves_on=serves_on,
            redirects_from=redirects_from,
            redirect_status=redirect_status,
            certificate_hosts=certificate_hosts,
            apex_delivery=apex_delivery,
            apex_deliverable=apex_deliverable,
        )

        site_canonical_host.additional_properties = d
        return site_canonical_host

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
