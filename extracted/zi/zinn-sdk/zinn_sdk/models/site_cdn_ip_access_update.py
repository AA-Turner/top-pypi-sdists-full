from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCdnIpAccessUpdate")


@_attrs_define
class SiteCdnIpAccessUpdate:
    """
    Attributes:
        allow (list[str]):
        block (list[str]):
    """

    allow: list[str]
    block: list[str]

    def to_dict(self) -> dict[str, Any]:
        allow = self.allow

        block = self.block

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allow": allow,
                "block": block,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allow = cast(list[str], d.pop("allow"))

        block = cast(list[str], d.pop("block"))

        site_cdn_ip_access_update = cls(
            allow=allow,
            block=block,
        )

        return site_cdn_ip_access_update
