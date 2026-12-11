from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CachePurgeRequest")


@_attrs_define
class CachePurgeRequest:
    """
    Attributes:
        urls (list[str] | Unset): Absolute URLs to purge. Omit or empty to purge all cached content.
        prefix (str | Unset): A path prefix such as `/blog/` (P6e-018): purges only what is cached under it. Not with
            `urls`. A network that cannot purge by path answers `422` `refusal.edge.prefixPurgeUnsupported` and nothing is
            purged.
    """

    urls: list[str] | Unset = UNSET
    prefix: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        urls: list[str] | Unset = UNSET
        if not isinstance(self.urls, Unset):
            urls = self.urls

        prefix = self.prefix

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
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

        cache_purge_request = cls(
            urls=urls,
            prefix=prefix,
        )

        cache_purge_request.additional_properties = d
        return cache_purge_request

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
