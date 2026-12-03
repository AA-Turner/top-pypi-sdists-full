from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_cdn_ip_access_asn_presets import SiteCdnIpAccessAsnPresets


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
        block_asns (list[int]):
        max_asns (int):  Example: 100.
        asn_presets (SiteCdnIpAccessAsnPresets):
    """

    site_id: UUID
    supported: bool
    allow: list[str]
    block: list[str]
    max_entries: int
    block_asns: list[int]
    max_asns: int
    asn_presets: SiteCdnIpAccessAsnPresets

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        allow = self.allow

        block = self.block

        max_entries = self.max_entries

        block_asns = self.block_asns

        max_asns = self.max_asns

        asn_presets = self.asn_presets.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "allow": allow,
                "block": block,
                "max_entries": max_entries,
                "block_asns": block_asns,
                "max_asns": max_asns,
                "asn_presets": asn_presets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_ip_access_asn_presets import SiteCdnIpAccessAsnPresets  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        allow = cast(list[str], d.pop("allow"))

        block = cast(list[str], d.pop("block"))

        max_entries = d.pop("max_entries")

        block_asns = cast(list[int], d.pop("block_asns"))

        max_asns = d.pop("max_asns")

        asn_presets = SiteCdnIpAccessAsnPresets.from_dict(d.pop("asn_presets"))

        site_cdn_ip_access = cls(
            site_id=site_id,
            supported=supported,
            allow=allow,
            block=block,
            max_entries=max_entries,
            block_asns=block_asns,
            max_asns=max_asns,
            asn_presets=asn_presets,
        )

        return site_cdn_ip_access
