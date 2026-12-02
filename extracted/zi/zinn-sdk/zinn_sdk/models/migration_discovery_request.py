from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="MigrationDiscoveryRequest")


@_attrs_define
class MigrationDiscoveryRequest:
    """⛔ A hostname, and deliberately **nothing else**. The whole value of this step is that it runs before a password
    exists — a prospect can be told what they are on, and what we will be able to take, without having trusted us with
    anything. A credential field here would put a third party's login on the wire for a request that cannot use it.

        Attributes:
            host (str): The server address the current host gave them, e.g. `server123.theirhost.com`. A hostname, not a web
                address — no scheme and no path. The customer's own domain works too when it still resolves to the old host.
    """

    host: str

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "host": host,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        migration_discovery_request = cls(
            host=host,
        )

        return migration_discovery_request
