from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.readiness_database import ReadinessDatabase
from ..models.readiness_reason import ReadinessReason
from ..models.readiness_status import ReadinessStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="Readiness")


@_attrs_define
class Readiness:
    """
    Attributes:
        status (ReadinessStatus):
        reason (ReadinessReason | Unset):
        warm (int | Unset): With `reason=warming`, how many of this instance's workers are warm.
        workers (int | Unset): With `reason=warming`, how many workers must be warm before it is ready.
        version (str | Unset):
        database (ReadinessDatabase | Unset): With `status=ready`: the database has not answered this instance's latest
            check, but it answered within the readiness grace (45 s), so the instance stays in service through a shared blip
            such as a switchover (D50901).
    """

    status: ReadinessStatus
    reason: ReadinessReason | Unset = UNSET
    warm: int | Unset = UNSET
    workers: int | Unset = UNSET
    version: str | Unset = UNSET
    database: ReadinessDatabase | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        warm = self.warm

        workers = self.workers

        version = self.version

        database: str | Unset = UNSET
        if not isinstance(self.database, Unset):
            database = self.database.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if warm is not UNSET:
            field_dict["warm"] = warm
        if workers is not UNSET:
            field_dict["workers"] = workers
        if version is not UNSET:
            field_dict["version"] = version
        if database is not UNSET:
            field_dict["database"] = database

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = ReadinessStatus(d.pop("status"))

        _reason = d.pop("reason", UNSET)
        reason: ReadinessReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = ReadinessReason(_reason)

        warm = d.pop("warm", UNSET)

        workers = d.pop("workers", UNSET)

        version = d.pop("version", UNSET)

        _database = d.pop("database", UNSET)
        database: ReadinessDatabase | Unset
        if isinstance(_database, Unset):
            database = UNSET
        else:
            database = ReadinessDatabase(_database)

        readiness = cls(
            status=status,
            reason=reason,
            warm=warm,
            workers=workers,
            version=version,
            database=database,
        )

        readiness.additional_properties = d
        return readiness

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
