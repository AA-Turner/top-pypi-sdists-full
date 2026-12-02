from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCdnIpAccess")


@_attrs_define
class SiteCdnIpAccess:
    """
    Attributes:
        site_id (UUID):
        supported (bool):
        allow (list[str]):
        block (list[str]):
        max_entries (int):  Example: 150.
    """

    site_id: UUID
    supported: bool
    allow: list[str]
    block: list[str]
    max_entries: int

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        allow = self.allow

        block = self.block

        max_entries = self.max_entries

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "allow": allow,
                "block": block,
                "max_entries": max_entries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        allow = cast(list[str], d.pop("allow"))

        block = cast(list[str], d.pop("block"))

        max_entries = d.pop("max_entries")

        site_cdn_ip_access = cls(
            site_id=site_id,
            supported=supported,
            allow=allow,
            block=block,
            max_entries=max_entries,
        )

        return site_cdn_ip_access
