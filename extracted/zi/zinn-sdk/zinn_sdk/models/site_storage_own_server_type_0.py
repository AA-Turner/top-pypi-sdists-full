from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteStorageOwnServerType0")


@_attrs_define
class SiteStorageOwnServerType0:
    """Set when the site runs on a server the customer owns: it uses that server's disk and no storage pack is sold for it.
    The figures are the server's own and null when it has not reported lately. `can_grow` says whether a larger server
    can be chosen.

        Attributes:
            server_id (UUID):
            server_name (str):
            disk_total_mb (int | None):
            disk_used_mb (int | None):
            reserve_mb (int | None): Kept free for the system.
            percent (int | None):
            can_grow (bool):
    """

    server_id: UUID
    server_name: str
    disk_total_mb: int | None
    disk_used_mb: int | None
    reserve_mb: int | None
    percent: int | None
    can_grow: bool

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        server_name = self.server_name

        disk_total_mb: int | None
        disk_total_mb = self.disk_total_mb

        disk_used_mb: int | None
        disk_used_mb = self.disk_used_mb

        reserve_mb: int | None
        reserve_mb = self.reserve_mb

        percent: int | None
        percent = self.percent

        can_grow = self.can_grow

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "server_name": server_name,
                "disk_total_mb": disk_total_mb,
                "disk_used_mb": disk_used_mb,
                "reserve_mb": reserve_mb,
                "percent": percent,
                "can_grow": can_grow,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        server_name = d.pop("server_name")

        def _parse_disk_total_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_total_mb = _parse_disk_total_mb(d.pop("disk_total_mb"))

        def _parse_disk_used_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_used_mb = _parse_disk_used_mb(d.pop("disk_used_mb"))

        def _parse_reserve_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        reserve_mb = _parse_reserve_mb(d.pop("reserve_mb"))

        def _parse_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        percent = _parse_percent(d.pop("percent"))

        can_grow = d.pop("can_grow")

        site_storage_own_server_type_0 = cls(
            server_id=server_id,
            server_name=server_name,
            disk_total_mb=disk_total_mb,
            disk_used_mb=disk_used_mb,
            reserve_mb=reserve_mb,
            percent=percent,
            can_grow=can_grow,
        )

        return site_storage_own_server_type_0
