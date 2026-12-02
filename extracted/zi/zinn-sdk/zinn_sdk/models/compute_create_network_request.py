from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeCreateNetworkRequest")


@_attrs_define
class ComputeCreateNetworkRequest:
    """
    Attributes:
        name (str):
        ip_range (str): A private IPv4 block, like `10.10.0.0/16`.
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    name: str
    ip_range: str
    server_id: UUID

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        ip_range = self.ip_range

        server_id = str(self.server_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "ip_range": ip_range,
                "server_id": server_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        ip_range = d.pop("ip_range")

        server_id = UUID(d.pop("server_id"))

        compute_create_network_request = cls(
            name=name,
            ip_range=ip_range,
            server_id=server_id,
        )

        return compute_create_network_request
