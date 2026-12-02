from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_carried_cron_job_kind import MigrationCarriedCronJobKind

T = TypeVar("T", bound="MigrationCarriedCronJob")


@_attrs_define
class MigrationCarriedCronJob:
    """
    Attributes:
        id (UUID):
        name (str):
        kind (MigrationCarriedCronJobKind):
        enabled (bool):
    """

    id: UUID
    name: str
    kind: MigrationCarriedCronJobKind
    enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        kind = self.kind.value

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "kind": kind,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        kind = MigrationCarriedCronJobKind(d.pop("kind"))

        enabled = d.pop("enabled")

        migration_carried_cron_job = cls(
            id=id,
            name=name,
            kind=kind,
            enabled=enabled,
        )

        migration_carried_cron_job.additional_properties = d
        return migration_carried_cron_job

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
