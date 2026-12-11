from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PurgeSiteCdnBody")


@_attrs_define
class PurgeSiteCdnBody:
    """
    Attributes:
        urls (list[str] | Unset): Full http(s) URLs on this site's domain or its subdomains.
        prefix (str | Unset): A path prefix on this site such as `/blog/`: purges only the cached objects under it
            (P6e-018). Not with `urls`; no scheme, host or query.
    """

    urls: list[str] | Unset = UNSET
    prefix: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        urls: list[str] | Unset = UNSET
        if not isinstance(self.urls, Unset):
            urls = self.urls

        prefix = self.prefix

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if urls is not UNSET:
            field_dict["urls"] = urls
        if prefix is not UNSET:
            field_dict["prefix"] = prefix

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        urls = cast(list[str], d.pop("urls", UNSET))

        prefix = d.pop("prefix", UNSET)

        purge_site_cdn_body = cls(
            urls=urls,
            prefix=prefix,
        )

        return purge_site_cdn_body
