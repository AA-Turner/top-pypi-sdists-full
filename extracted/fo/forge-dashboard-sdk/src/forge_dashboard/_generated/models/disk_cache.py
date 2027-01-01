from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="DiskCache")



@_attrs_define
class DiskCache:
    """ 
        Attributes:
            name (str): Which cache, such as `thumbnails`.
            enabled (bool): False when the cache is off or its directory could not be used, so requests go without it.
            entries (int): How many files it holds.
            bytes_ (int): What those files take on disk.
            max_bytes (int): The cap it evicts down to, least recently used first.
            hits (int): Lookups it answered since the server started.
            misses (int): Lookups it could not answer since the server started.
     """

    name: str
    enabled: bool
    entries: int
    bytes_: int
    max_bytes: int
    hits: int
    misses: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        name = self.name

        enabled = self.enabled

        entries = self.entries

        bytes_ = self.bytes_

        max_bytes = self.max_bytes

        hits = self.hits

        misses = self.misses


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "enabled": enabled,
            "entries": entries,
            "bytes": bytes_,
            "maxBytes": max_bytes,
            "hits": hits,
            "misses": misses,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        enabled = d.pop("enabled")

        entries = d.pop("entries")

        bytes_ = d.pop("bytes")

        max_bytes = d.pop("maxBytes")

        hits = d.pop("hits")

        misses = d.pop("misses")

        disk_cache = cls(
            name=name,
            enabled=enabled,
            entries=entries,
            bytes_=bytes_,
            max_bytes=max_bytes,
            hits=hits,
            misses=misses,
        )


        disk_cache.additional_properties = d
        return disk_cache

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
