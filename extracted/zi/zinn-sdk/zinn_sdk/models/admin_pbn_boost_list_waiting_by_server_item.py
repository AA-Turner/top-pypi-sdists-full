from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminPbnBoostListWaitingByServerItem")


@_attrs_define
class AdminPbnBoostListWaitingByServerItem:
    """
    Attributes:
        server (str):
        sites (int):
    """

    server: str
    sites: int

    def to_dict(self) -> dict[str, Any]:
        server = self.server

        sites = self.sites

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server": server,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server = d.pop("server")

        sites = d.pop("sites")

        admin_pbn_boost_list_waiting_by_server_item = cls(
            server=server,
            sites=sites,
        )

        return admin_pbn_boost_list_waiting_by_server_item
