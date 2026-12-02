from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeMoveFloatingIpRequest")


@_attrs_define
class ComputeMoveFloatingIpRequest:
    """
    Attributes:
        to_server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    to_server_id: UUID

    def to_dict(self) -> dict[str, Any]:
        to_server_id = str(self.to_server_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "to_server_id": to_server_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to_server_id = UUID(d.pop("to_server_id"))

        compute_move_floating_ip_request = cls(
            to_server_id=to_server_id,
        )

        return compute_move_floating_ip_request
