from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.box_incident_rebuild_type_1_jobs import BoxIncidentRebuildType1Jobs


T = TypeVar("T", bound="BoxIncidentRebuildType1")


@_attrs_define
class BoxIncidentRebuildType1:
    """
    Attributes:
        batch_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        jobs (BoxIncidentRebuildType1Jobs | Unset): Migration jobs of the rebuild batch, counted by status.
    """

    batch_id: UUID | Unset = UNSET
    jobs: BoxIncidentRebuildType1Jobs | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        batch_id: str | Unset = UNSET
        if not isinstance(self.batch_id, Unset):
            batch_id = str(self.batch_id)

        jobs: dict[str, Any] | Unset = UNSET
        if not isinstance(self.jobs, Unset):
            jobs = self.jobs.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if batch_id is not UNSET:
            field_dict["batchId"] = batch_id
        if jobs is not UNSET:
            field_dict["jobs"] = jobs

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.box_incident_rebuild_type_1_jobs import BoxIncidentRebuildType1Jobs  # noqa: PLC0415

        d = dict(src_dict)
        _batch_id = d.pop("batchId", UNSET)
        batch_id: UUID | Unset
        if isinstance(_batch_id, Unset):
            batch_id = UNSET
        else:
            batch_id = UUID(_batch_id)

        _jobs = d.pop("jobs", UNSET)
        jobs: BoxIncidentRebuildType1Jobs | Unset
        if isinstance(_jobs, Unset):
            jobs = UNSET
        else:
            jobs = BoxIncidentRebuildType1Jobs.from_dict(_jobs)

        box_incident_rebuild_type_1 = cls(
            batch_id=batch_id,
            jobs=jobs,
        )

        box_incident_rebuild_type_1.additional_properties = d
        return box_incident_rebuild_type_1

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
