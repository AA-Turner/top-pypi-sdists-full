from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeNamedFirewallFollowerRequest")


@_attrs_define
class ComputeNamedFirewallFollowerRequest:
    """
    Attributes:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    server_id: UUID

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        compute_named_firewall_follower_request = cls(
            server_id=server_id,
        )

        return compute_named_firewall_follower_request
