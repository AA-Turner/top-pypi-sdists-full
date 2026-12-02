from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_batch import MigrationBatch
    from ..models.migration_decommission_state import MigrationDecommissionState
    from ..models.migration_job import MigrationJob


T = TypeVar("T", bound="MigrationBatchDetail")


@_attrs_define
class MigrationBatchDetail:
    """
    Attributes:
        batch (MigrationBatch): A named set of moves with one reason. A batch is a queue, not a transaction.
        jobs (list[MigrationJob]):
        decommission (MigrationDecommissionState | Unset): Whether the source server can actually be switched off —
            **measured, not inferred**. `complete` requires the box to be drained as well as empty: an undrained host can
            refill the moment a customer creates a site, so "complete" is not a claim that can be made about it however
            empty it is right now.
    """

    batch: MigrationBatch
    jobs: list[MigrationJob]
    decommission: MigrationDecommissionState | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        batch = self.batch.to_dict()

        jobs = []
        for jobs_item_data in self.jobs:
            jobs_item = jobs_item_data.to_dict()
            jobs.append(jobs_item)

        decommission: dict[str, Any] | Unset = UNSET
        if not isinstance(self.decommission, Unset):
            decommission = self.decommission.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "batch": batch,
                "jobs": jobs,
            }
        )
        if decommission is not UNSET:
            field_dict["decommission"] = decommission

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_batch import MigrationBatch  # noqa: PLC0415
        from ..models.migration_decommission_state import MigrationDecommissionState  # noqa: PLC0415
        from ..models.migration_job import MigrationJob  # noqa: PLC0415

        d = dict(src_dict)
        batch = MigrationBatch.from_dict(d.pop("batch"))

        jobs = []
        _jobs = d.pop("jobs")
        for jobs_item_data in _jobs:
            jobs_item = MigrationJob.from_dict(jobs_item_data)

            jobs.append(jobs_item)

        _decommission = d.pop("decommission", UNSET)
        decommission: MigrationDecommissionState | Unset
        if isinstance(_decommission, Unset):
            decommission = UNSET
        else:
            decommission = MigrationDecommissionState.from_dict(_decommission)

        migration_batch_detail = cls(
            batch=batch,
            jobs=jobs,
            decommission=decommission,
        )

        migration_batch_detail.additional_properties = d
        return migration_batch_detail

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
