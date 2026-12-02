from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MigrationDecommissionState")


@_attrs_define
class MigrationDecommissionState:
    """Whether the source server can actually be switched off — **measured, not inferred**. `complete` requires the box to
    be drained as well as empty: an undrained host can refill the moment a customer creates a site, so "complete" is not
    a claim that can be made about it however empty it is right now.

        Attributes:
            worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            hostname (str):
            remaining_sites (int):
            open_jobs (int):
            drained (bool):
            complete (bool):
    """

    worker_id: UUID
    hostname: str
    remaining_sites: int
    open_jobs: int
    drained: bool
    complete: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        worker_id = str(self.worker_id)

        hostname = self.hostname

        remaining_sites = self.remaining_sites

        open_jobs = self.open_jobs

        drained = self.drained

        complete = self.complete

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "worker_id": worker_id,
                "hostname": hostname,
                "remaining_sites": remaining_sites,
                "open_jobs": open_jobs,
                "drained": drained,
                "complete": complete,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        worker_id = UUID(d.pop("worker_id"))

        hostname = d.pop("hostname")

        remaining_sites = d.pop("remaining_sites")

        open_jobs = d.pop("open_jobs")

        drained = d.pop("drained")

        complete = d.pop("complete")

        migration_decommission_state = cls(
            worker_id=worker_id,
            hostname=hostname,
            remaining_sites=remaining_sites,
            open_jobs=open_jobs,
            drained=drained,
            complete=complete,
        )

        migration_decommission_state.additional_properties = d
        return migration_decommission_state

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
