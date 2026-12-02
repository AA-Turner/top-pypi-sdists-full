from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.origin_load_cache_bypass_cause import OriginLoadCacheBypassCause
from ..models.origin_load_cache_bypass_sources_item import OriginLoadCacheBypassSourcesItem

T = TypeVar("T", bound="OriginLoadCacheBypass")


@_attrs_define
class OriginLoadCacheBypass:
    """Why guest pages are not cached: the site's guest responses set cookies, so the page cache stores nothing and every
    visitor waits for PHP. Read from one cookieless guest GET of the home page, at most once an hour, and only for a
    site the origin-load signal already flags (watching or slow) - never a sweep of every site (docs/1110 §4a, §6).

        Attributes:
            cause (OriginLoadCacheBypassCause):
            cookies (list[str]): Cookie NAMES the guest response set (never values; edge cookies dropped).
            sources (list[OriginLoadCacheBypassSourcesItem]): Generic kind of plugin behind each name, derived only from the
                names seen.
            probed_at (datetime.datetime):
    """

    cause: OriginLoadCacheBypassCause
    cookies: list[str]
    sources: list[OriginLoadCacheBypassSourcesItem]
    probed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cause = self.cause.value

        cookies = self.cookies

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.value
            sources.append(sources_item)

        probed_at = self.probed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cause": cause,
                "cookies": cookies,
                "sources": sources,
                "probed_at": probed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cause = OriginLoadCacheBypassCause(d.pop("cause"))

        cookies = cast(list[str], d.pop("cookies"))

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = OriginLoadCacheBypassSourcesItem(sources_item_data)

            sources.append(sources_item)

        probed_at = datetime.datetime.fromisoformat(d.pop("probed_at"))

        origin_load_cache_bypass = cls(
            cause=cause,
            cookies=cookies,
            sources=sources,
            probed_at=probed_at,
        )

        origin_load_cache_bypass.additional_properties = d
        return origin_load_cache_bypass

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
