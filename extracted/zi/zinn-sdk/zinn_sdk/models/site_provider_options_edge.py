from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_provider_options_edge_cdn import SiteProviderOptionsEdgeCdn
from ..models.site_provider_options_edge_dns import SiteProviderOptionsEdgeDns

T = TypeVar("T", bound="SiteProviderOptionsEdge")


@_attrs_define
class SiteProviderOptionsEdge:
    """Which CDN and DNS choices this product line has at all (owner rule 2026-11-25). `cdn` is `full` (the free Zinn® edge
    network on by default once the site has its own domain, Premium CDN, or the customer's own CDN), `byo_only` (the
    customer's own CDN only; files hosting) or `none`. `dns` is `ours_or_own` (our nameservers or the customer's own
    DNS), `optional` (our nameservers only if asked; cloud and private cloud) or `none`. `vendor_picker` is true only on
    Footprint-Free, the one line whose customer names the CDN and DNS vendor; elsewhere `cdn.vendors` and `dns.vendors`
    are empty and `POST /v1/sites` refuses `cdn_vendor` and `dns_vendor`.

        Attributes:
            cdn (SiteProviderOptionsEdgeCdn):
            dns (SiteProviderOptionsEdgeDns):
            vendor_picker (bool):
    """

    cdn: SiteProviderOptionsEdgeCdn
    dns: SiteProviderOptionsEdgeDns
    vendor_picker: bool

    def to_dict(self) -> dict[str, Any]:
        cdn = self.cdn.value

        dns = self.dns.value

        vendor_picker = self.vendor_picker

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cdn": cdn,
                "dns": dns,
                "vendor_picker": vendor_picker,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cdn = SiteProviderOptionsEdgeCdn(d.pop("cdn"))

        dns = SiteProviderOptionsEdgeDns(d.pop("dns"))

        vendor_picker = d.pop("vendor_picker")

        site_provider_options_edge = cls(
            cdn=cdn,
            dns=dns,
            vendor_picker=vendor_picker,
        )

        return site_provider_options_edge
