from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MigrationPlannedTarget")


@_attrs_define
class MigrationPlannedTarget:
    """One planned destination, and enough of *why* for an operator to disagree.

    Attributes:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):
        placed_after (int): Sites on the box **after** this move — the pair with `capacity`, so the resulting load can
            be re-derived rather than trusted.
        capacity (int):
        same_org_neighbours (int): How many of this site's org's sites already sit on the chosen box. Zero is the right
            answer for a footprint-separation move, and is why that reason re-orders the candidates.
        region (str | Unset):
        pool (str | Unset):
    """

    worker_id: UUID
    hostname: str
    placed_after: int
    capacity: int
    same_org_neighbours: int
    region: str | Unset = UNSET
    pool: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        worker_id = str(self.worker_id)

        hostname = self.hostname

        placed_after = self.placed_after

        capacity = self.capacity

        same_org_neighbours = self.same_org_neighbours

        region = self.region

        pool = self.pool

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "worker_id": worker_id,
                "hostname": hostname,
                "placed_after": placed_after,
                "capacity": capacity,
                "same_org_neighbours": same_org_neighbours,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region
        if pool is not UNSET:
            field_dict["pool"] = pool

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        worker_id = UUID(d.pop("worker_id"))

        hostname = d.pop("hostname")

        placed_after = d.pop("placed_after")

        capacity = d.pop("capacity")

        same_org_neighbours = d.pop("same_org_neighbours")

        region = d.pop("region", UNSET)

        pool = d.pop("pool", UNSET)

        migration_planned_target = cls(
            worker_id=worker_id,
            hostname=hostname,
            placed_after=placed_after,
            capacity=capacity,
            same_org_neighbours=same_org_neighbours,
            region=region,
            pool=pool,
        )

        migration_planned_target.additional_properties = d
        return migration_planned_target

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
