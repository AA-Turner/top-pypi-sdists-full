from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeNetworkAttachment")


@_attrs_define
class ComputeNetworkAttachment:
    """
    Attributes:
        network_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        ip (str):
    """

    network_id: UUID
    ip: str

    def to_dict(self) -> dict[str, Any]:
        network_id = str(self.network_id)

        ip = self.ip

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "network_id": network_id,
                "ip": ip,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network_id = UUID(d.pop("network_id"))

        ip = d.pop("ip")

        compute_network_attachment = cls(
            network_id=network_id,
            ip=ip,
        )

        return compute_network_attachment
