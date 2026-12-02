from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteBlockedAddressesBody")


@_attrs_define
class SetSiteBlockedAddressesBody:
    """
    Attributes:
        addresses (list[str]): The whole block list. An empty array unblocks everybody. Values are canonicalised, so
            what comes back in `SiteProtection.blocked_addresses` is what is actually in force. Example: ['203.0.113.7',
            '198.51.100.0/24'].
    """

    addresses: list[str]

    def to_dict(self) -> dict[str, Any]:
        addresses = self.addresses

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "addresses": addresses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        addresses = cast(list[str], d.pop("addresses"))

        set_site_blocked_addresses_body = cls(
            addresses=addresses,
        )

        return set_site_blocked_addresses_body
