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
    """

    urls: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        urls: list[str] | Unset = UNSET
        if not isinstance(self.urls, Unset):
            urls = self.urls

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if urls is not UNSET:
            field_dict["urls"] = urls

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        urls = cast(list[str], d.pop("urls", UNSET))

        purge_site_cdn_body = cls(
            urls=urls,
        )

        return purge_site_cdn_body
