from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_private_network_status import ComputePrivateNetworkStatus

if TYPE_CHECKING:
    from ..models.compute_private_network_members_item import ComputePrivateNetworkMembersItem


T = TypeVar("T", bound="ComputePrivateNetwork")


@_attrs_define
class ComputePrivateNetwork:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        ip_range (str):
        network_zone (str): The area in words (e.g. `Central Europe`), empty when unnamed; never a supplier code.
        status (ComputePrivateNetworkStatus):
        cluster_id (str): The cluster that owns this network, or blank.
        members (list[ComputePrivateNetworkMembersItem]):
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    ip_range: str
    network_zone: str
    status: ComputePrivateNetworkStatus
    cluster_id: str
    members: list[ComputePrivateNetworkMembersItem]
    created_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        ip_range = self.ip_range

        network_zone = self.network_zone

        status = self.status.value

        cluster_id = self.cluster_id

        members = []
        for members_item_data in self.members:
            members_item = members_item_data.to_dict()
            members.append(members_item)

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "ip_range": ip_range,
                "network_zone": network_zone,
                "status": status,
                "cluster_id": cluster_id,
                "members": members,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_private_network_members_item import ComputePrivateNetworkMembersItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        ip_range = d.pop("ip_range")

        network_zone = d.pop("network_zone")

        status = ComputePrivateNetworkStatus(d.pop("status"))

        cluster_id = d.pop("cluster_id")

        members = []
        _members = d.pop("members")
        for members_item_data in _members:
            members_item = ComputePrivateNetworkMembersItem.from_dict(members_item_data)

            members.append(members_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        compute_private_network = cls(
            id=id,
            name=name,
            ip_range=ip_range,
            network_zone=network_zone,
            status=status,
            cluster_id=cluster_id,
            members=members,
            created_at=created_at,
        )

        return compute_private_network
