from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="IndexMonitoringSitemapPreview")


@_attrs_define
class IndexMonitoringSitemapPreview:
    """
    Attributes:
        fqdn (str):
        sitemap_url (None | str): The sitemap that answered; `null` when none could be read.
        found (int): Page paths on `fqdn` the sitemap lists (the home page is not one).
        already_monitored (int): How many of those this organisation already monitors.
        paths (list[str]): The paths not yet monitored, in sitemap order, no leading or trailing slash, capped at the
            per-organisation ceiling of 500.
        room (int): How many more pages the plan allowance (and the row ceiling) lets this organisation add now.
        other_host (int): Page URLs in the sitemap on a different host, which are not offered.
        other_host_name (str): The commonest such host, or empty.
    """

    fqdn: str
    sitemap_url: None | str
    found: int
    already_monitored: int
    paths: list[str]
    room: int
    other_host: int
    other_host_name: str

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        sitemap_url: None | str
        sitemap_url = self.sitemap_url

        found = self.found

        already_monitored = self.already_monitored

        paths = self.paths

        room = self.room

        other_host = self.other_host

        other_host_name = self.other_host_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
                "sitemap_url": sitemap_url,
                "found": found,
                "already_monitored": already_monitored,
                "paths": paths,
                "room": room,
                "other_host": other_host,
                "other_host_name": other_host_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        def _parse_sitemap_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        sitemap_url = _parse_sitemap_url(d.pop("sitemap_url"))

        found = d.pop("found")

        already_monitored = d.pop("already_monitored")

        paths = cast(list[str], d.pop("paths"))

        room = d.pop("room")

        other_host = d.pop("other_host")

        other_host_name = d.pop("other_host_name")

        index_monitoring_sitemap_preview = cls(
            fqdn=fqdn,
            sitemap_url=sitemap_url,
            found=found,
            already_monitored=already_monitored,
            paths=paths,
            room=room,
            other_host=other_host,
            other_host_name=other_host_name,
        )

        return index_monitoring_sitemap_preview
