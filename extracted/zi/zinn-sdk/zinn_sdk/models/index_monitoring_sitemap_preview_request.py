from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="IndexMonitoringSitemapPreviewRequest")


@_attrs_define
class IndexMonitoringSitemapPreviewRequest:
    """
    Attributes:
        fqdn (str): The host whose sitemap to read, e.g. `example.com`.
        sitemap_url (str | Unset): A sitemap address on `fqdn`. Optional; without it the usual places are tried.
    """

    fqdn: str
    sitemap_url: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        sitemap_url = self.sitemap_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if sitemap_url is not UNSET:
            field_dict["sitemap_url"] = sitemap_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        sitemap_url = d.pop("sitemap_url", UNSET)

        index_monitoring_sitemap_preview_request = cls(
            fqdn=fqdn,
            sitemap_url=sitemap_url,
        )

        return index_monitoring_sitemap_preview_request
