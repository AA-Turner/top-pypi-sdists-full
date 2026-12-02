from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.worker_identity_status import WorkerIdentityStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkerIdentity")


@_attrs_define
class WorkerIdentity:
    """The host's placement identity as the **engine** knows it. The engine tells the box what it is placed as, not the
    other way round, so a box's journal shows the pool and capacity it is really serving under rather than what its
    local env file claims.

        Attributes:
            worker_id (UUID | Unset):
            hostname (str | Unset):
            status (WorkerIdentityStatus | Unset):
            accepts_deploys (bool | Unset):
            region (str | Unset):
            pool (str | Unset):
            driver (str | Unset):
            capacity (int | Unset):
            product_lines (list[str] | Unset):
            heartbeat_interval_seconds (int | Unset): How often to heartbeat, decided engine-side. The box no longer reads
                its own interval from an env file, so "the host-down window is ten missed beats" stays a fact about the
                deployment rather than something one machine's config could quietly break.
    """

    worker_id: UUID | Unset = UNSET
    hostname: str | Unset = UNSET
    status: WorkerIdentityStatus | Unset = UNSET
    accepts_deploys: bool | Unset = UNSET
    region: str | Unset = UNSET
    pool: str | Unset = UNSET
    driver: str | Unset = UNSET
    capacity: int | Unset = UNSET
    product_lines: list[str] | Unset = UNSET
    heartbeat_interval_seconds: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        worker_id: str | Unset = UNSET
        if not isinstance(self.worker_id, Unset):
            worker_id = str(self.worker_id)

        hostname = self.hostname

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        accepts_deploys = self.accepts_deploys

        region = self.region

        pool = self.pool

        driver = self.driver

        capacity = self.capacity

        product_lines: list[str] | Unset = UNSET
        if not isinstance(self.product_lines, Unset):
            product_lines = self.product_lines

        heartbeat_interval_seconds = self.heartbeat_interval_seconds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if worker_id is not UNSET:
            field_dict["worker_id"] = worker_id
        if hostname is not UNSET:
            field_dict["hostname"] = hostname
        if status is not UNSET:
            field_dict["status"] = status
        if accepts_deploys is not UNSET:
            field_dict["accepts_deploys"] = accepts_deploys
        if region is not UNSET:
            field_dict["region"] = region
        if pool is not UNSET:
            field_dict["pool"] = pool
        if driver is not UNSET:
            field_dict["driver"] = driver
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if product_lines is not UNSET:
            field_dict["product_lines"] = product_lines
        if heartbeat_interval_seconds is not UNSET:
            field_dict["heartbeat_interval_seconds"] = heartbeat_interval_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _worker_id = d.pop("worker_id", UNSET)
        worker_id: UUID | Unset
        if isinstance(_worker_id, Unset):
            worker_id = UNSET
        else:
            worker_id = UUID(_worker_id)

        hostname = d.pop("hostname", UNSET)

        _status = d.pop("status", UNSET)
        status: WorkerIdentityStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = WorkerIdentityStatus(_status)

        accepts_deploys = d.pop("accepts_deploys", UNSET)

        region = d.pop("region", UNSET)

        pool = d.pop("pool", UNSET)

        driver = d.pop("driver", UNSET)

        capacity = d.pop("capacity", UNSET)

        product_lines = cast(list[str], d.pop("product_lines", UNSET))

        heartbeat_interval_seconds = d.pop("heartbeat_interval_seconds", UNSET)

        worker_identity = cls(
            worker_id=worker_id,
            hostname=hostname,
            status=status,
            accepts_deploys=accepts_deploys,
            region=region,
            pool=pool,
            driver=driver,
            capacity=capacity,
            product_lines=product_lines,
            heartbeat_interval_seconds=heartbeat_interval_seconds,
        )

        worker_identity.additional_properties = d
        return worker_identity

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
