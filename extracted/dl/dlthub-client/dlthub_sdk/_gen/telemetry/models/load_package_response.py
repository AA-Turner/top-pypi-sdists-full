from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..models.load_package_status import LoadPackageStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="LoadPackageResponse")


@_attrs_define
class LoadPackageResponse:
    """
    Attributes:
        id (UUID): Runtime id of the load package.
        load_id (str): dlt load id of the package.
        completed_at (datetime.datetime | None | Unset): When dlt completed the package, UTC; `null` while not
            completed.
        completed_job_count (int | None | Unset): Jobs that completed. Default: 0.
        failed_job_count (int | None | Unset): Jobs that failed. Default: 0.
        has_failed_load_jobs (bool | None | Unset): True when any load job of the package failed. Default: False.
        has_schema_migration (bool | None | Unset): True when loading this package created or changed user tables
            (`_dlt_*` tables are ignored). Default: False.
        is_pending (bool | None | Unset): True when the package is not fully loaded yet. Default: False.
        is_total_rows_loaded_partial (bool | Unset): True when a table of this package was loaded without a row count
            (see `is_row_count_unknown`): `total_rows_loaded` then covers only the tables that were counted, a lower bound.
            Default: False.
        job_count (int | None | Unset): Number of jobs in the package. Default: 0.
        load_status (LoadPackageStatus | None | str | Unset): State dlt reported for the package; `loaded` means fully
            loaded.
        schema_hash (None | str | Unset): Version hash of that schema.
        schema_name (None | str | Unset): dlt schema the package was created with.
        total_bytes_loaded (int | None | Unset): Bytes that dlt prepared for loading in this package (size of the
            normalized files, or of the extracted files when normalize reported none). dlt does not report per-row load
            counts, so this is set even when loading failed. Default: 0.
        total_rows_loaded (int | None | Unset): Rows that dlt prepared for loading in this package (normalized rows, or
            extracted rows when normalize reported none), without the tables a SQL model loaded, which dlt counts as one
            item each. dlt does not report per-row load counts, so this is set even when loading failed. Default: 0.
    """

    id: UUID
    load_id: str
    completed_at: datetime.datetime | None | Unset = UNSET
    completed_job_count: int | None | Unset = 0
    failed_job_count: int | None | Unset = 0
    has_failed_load_jobs: bool | None | Unset = False
    has_schema_migration: bool | None | Unset = False
    is_pending: bool | None | Unset = False
    is_total_rows_loaded_partial: bool | Unset = False
    job_count: int | None | Unset = 0
    load_status: LoadPackageStatus | None | str | Unset = UNSET
    schema_hash: None | str | Unset = UNSET
    schema_name: None | str | Unset = UNSET
    total_bytes_loaded: int | None | Unset = 0
    total_rows_loaded: int | None | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        load_id = self.load_id

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        completed_job_count: int | None | Unset
        if isinstance(self.completed_job_count, Unset):
            completed_job_count = UNSET
        else:
            completed_job_count = self.completed_job_count

        failed_job_count: int | None | Unset
        if isinstance(self.failed_job_count, Unset):
            failed_job_count = UNSET
        else:
            failed_job_count = self.failed_job_count

        has_failed_load_jobs: bool | None | Unset
        if isinstance(self.has_failed_load_jobs, Unset):
            has_failed_load_jobs = UNSET
        else:
            has_failed_load_jobs = self.has_failed_load_jobs

        has_schema_migration: bool | None | Unset
        if isinstance(self.has_schema_migration, Unset):
            has_schema_migration = UNSET
        else:
            has_schema_migration = self.has_schema_migration

        is_pending: bool | None | Unset
        if isinstance(self.is_pending, Unset):
            is_pending = UNSET
        else:
            is_pending = self.is_pending

        is_total_rows_loaded_partial = self.is_total_rows_loaded_partial

        job_count: int | None | Unset
        if isinstance(self.job_count, Unset):
            job_count = UNSET
        else:
            job_count = self.job_count

        load_status: None | str | Unset
        if isinstance(self.load_status, Unset):
            load_status = UNSET
        elif isinstance(self.load_status, LoadPackageStatus):
            load_status = self.load_status.value
        else:
            load_status = self.load_status

        schema_hash: None | str | Unset
        if isinstance(self.schema_hash, Unset):
            schema_hash = UNSET
        else:
            schema_hash = self.schema_hash

        schema_name: None | str | Unset
        if isinstance(self.schema_name, Unset):
            schema_name = UNSET
        else:
            schema_name = self.schema_name

        total_bytes_loaded: int | None | Unset
        if isinstance(self.total_bytes_loaded, Unset):
            total_bytes_loaded = UNSET
        else:
            total_bytes_loaded = self.total_bytes_loaded

        total_rows_loaded: int | None | Unset
        if isinstance(self.total_rows_loaded, Unset):
            total_rows_loaded = UNSET
        else:
            total_rows_loaded = self.total_rows_loaded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "load_id": load_id,
            }
        )
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at
        if completed_job_count is not UNSET:
            field_dict["completed_job_count"] = completed_job_count
        if failed_job_count is not UNSET:
            field_dict["failed_job_count"] = failed_job_count
        if has_failed_load_jobs is not UNSET:
            field_dict["has_failed_load_jobs"] = has_failed_load_jobs
        if has_schema_migration is not UNSET:
            field_dict["has_schema_migration"] = has_schema_migration
        if is_pending is not UNSET:
            field_dict["is_pending"] = is_pending
        if is_total_rows_loaded_partial is not UNSET:
            field_dict["is_total_rows_loaded_partial"] = is_total_rows_loaded_partial
        if job_count is not UNSET:
            field_dict["job_count"] = job_count
        if load_status is not UNSET:
            field_dict["load_status"] = load_status
        if schema_hash is not UNSET:
            field_dict["schema_hash"] = schema_hash
        if schema_name is not UNSET:
            field_dict["schema_name"] = schema_name
        if total_bytes_loaded is not UNSET:
            field_dict["total_bytes_loaded"] = total_bytes_loaded
        if total_rows_loaded is not UNSET:
            field_dict["total_rows_loaded"] = total_rows_loaded

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        load_id = d.pop("load_id")

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        def _parse_completed_job_count(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        completed_job_count = _parse_completed_job_count(
            d.pop("completed_job_count", UNSET)
        )

        def _parse_failed_job_count(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        failed_job_count = _parse_failed_job_count(d.pop("failed_job_count", UNSET))

        def _parse_has_failed_load_jobs(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        has_failed_load_jobs = _parse_has_failed_load_jobs(
            d.pop("has_failed_load_jobs", UNSET)
        )

        def _parse_has_schema_migration(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        has_schema_migration = _parse_has_schema_migration(
            d.pop("has_schema_migration", UNSET)
        )

        def _parse_is_pending(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        is_pending = _parse_is_pending(d.pop("is_pending", UNSET))

        is_total_rows_loaded_partial = d.pop("is_total_rows_loaded_partial", UNSET)

        def _parse_job_count(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        job_count = _parse_job_count(d.pop("job_count", UNSET))

        def _parse_load_status(data: object) -> LoadPackageStatus | None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                load_status_type_0 = LoadPackageStatus(data)

                return load_status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LoadPackageStatus | None | str | Unset, data)

        load_status = _parse_load_status(d.pop("load_status", UNSET))

        def _parse_schema_hash(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        schema_hash = _parse_schema_hash(d.pop("schema_hash", UNSET))

        def _parse_schema_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        schema_name = _parse_schema_name(d.pop("schema_name", UNSET))

        def _parse_total_bytes_loaded(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total_bytes_loaded = _parse_total_bytes_loaded(
            d.pop("total_bytes_loaded", UNSET)
        )

        def _parse_total_rows_loaded(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total_rows_loaded = _parse_total_rows_loaded(d.pop("total_rows_loaded", UNSET))

        load_package_response = cls(
            id=id,
            load_id=load_id,
            completed_at=completed_at,
            completed_job_count=completed_job_count,
            failed_job_count=failed_job_count,
            has_failed_load_jobs=has_failed_load_jobs,
            has_schema_migration=has_schema_migration,
            is_pending=is_pending,
            is_total_rows_loaded_partial=is_total_rows_loaded_partial,
            job_count=job_count,
            load_status=load_status,
            schema_hash=schema_hash,
            schema_name=schema_name,
            total_bytes_loaded=total_bytes_loaded,
            total_rows_loaded=total_rows_loaded,
        )

        load_package_response.additional_properties = d
        return load_package_response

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
