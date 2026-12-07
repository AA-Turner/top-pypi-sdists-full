from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ImportConnectedServerSitesBody")


@_attrs_define
class ImportConnectedServerSitesBody:
    """
    Attributes:
        domains (list[str]):
        confirm (bool | Unset):  Default: False.
    """

    domains: list[str]
    confirm: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        domains = self.domains

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "domains": domains,
            }
        )
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domains = cast(list[str], d.pop("domains"))

        confirm = d.pop("confirm", UNSET)

        import_connected_server_sites_body = cls(
            domains=domains,
            confirm=confirm,
        )

        return import_connected_server_sites_body
