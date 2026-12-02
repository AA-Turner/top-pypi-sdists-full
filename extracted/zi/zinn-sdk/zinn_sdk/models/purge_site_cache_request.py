from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PurgeSiteCacheRequest")


@_attrs_define
class PurgeSiteCacheRequest:
    """An empty or absent `path` means "everything", which is the common case.

    Attributes:
        path (str | Unset): One path to drop at the CDN edge, relative to the site root (the server caches are cleared
            whole either way). Omit it, or send `""`, to clear the whole cache. Example: /wp-content/themes/zinn/style.css.
    """

    path: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if path is not UNSET:
            field_dict["path"] = path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path", UNSET)

        purge_site_cache_request = cls(
            path=path,
        )

        return purge_site_cache_request
