from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SftpAllowlist")


@_attrs_define
class SftpAllowlist:
    """The addresses a site's SFTP keys may log in from; empty means any address.

    Attributes:
        addresses (list[str]): IP addresses or CIDR ranges (at most 20 after duplicates are dropped). Example:
            ['203.0.113.7', '198.51.100.0/24'].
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

        sftp_allowlist = cls(
            addresses=addresses,
        )

        return sftp_allowlist
