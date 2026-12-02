from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputePrivateNetworkMembersItem")


@_attrs_define
class ComputePrivateNetworkMembersItem:
    """
    Attributes:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        ip (str):
    """

    server_id: UUID
    name: str
    ip: str

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        name = self.name

        ip = self.ip

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "name": name,
                "ip": ip,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        name = d.pop("name")

        ip = d.pop("ip")

        compute_private_network_members_item = cls(
            server_id=server_id,
            name=name,
            ip=ip,
        )

        return compute_private_network_members_item
