from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnIpAccessUpdate")


@_attrs_define
class SiteCdnIpAccessUpdate:
    """
    Attributes:
        allow (list[str]):
        block (list[str]):
        block_asns (list[int] | Unset):
    """

    allow: list[str]
    block: list[str]
    block_asns: list[int] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        allow = self.allow

        block = self.block

        block_asns: list[int] | Unset = UNSET
        if not isinstance(self.block_asns, Unset):
            block_asns = self.block_asns

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allow": allow,
                "block": block,
            }
        )
        if block_asns is not UNSET:
            field_dict["block_asns"] = block_asns

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allow = cast(list[str], d.pop("allow"))

        block = cast(list[str], d.pop("block"))

        block_asns = cast(list[int], d.pop("block_asns", UNSET))

        site_cdn_ip_access_update = cls(
            allow=allow,
            block=block,
            block_asns=block_asns,
        )

        return site_cdn_ip_access_update
