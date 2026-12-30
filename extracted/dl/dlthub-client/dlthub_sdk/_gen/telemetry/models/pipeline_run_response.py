from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..models.pipeline_run_status import PipelineRunStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="PipelineRunResponse")


@_attrs_define
class PipelineRunResponse:
    """
    Attributes:
        created_at (datetime.datetime): When this run was first stored from telemetry, UTC.
        id (UUID): ID of the pipeline run; not a job run ID.
        pipeline_name (str): Name of the dlt pipeline.
        status (PipelineRunStatus | str): `failed` when any step raised, otherwise `succeeded`.
        updated_at (datetime.datetime): When this run was last updated from telemetry, UTC.
        dataset_name (None | str | Unset): Dataset the run loaded into, from its load step; `null` when the run did not
            reach load.
        destination_name (None | str | Unset): Destination the run loaded to, from its load step; `null` when the run
            did not reach load.
        dlt_version (None | str | Unset): dlt version that ran the pipeline, from the trace's execution context.
        duration_ms (int | None | Unset): `finished_at` − `started_at` in milliseconds.
        error_message (None | str | Unset): Exception message of that step.
        error_step (None | str | Unset): First step that raised, for example `extract`, `normalize` or `load`.
        finished_at (datetime.datetime | None | Unset): End of the run from the dlt trace, UTC.
        has_schema_migration (bool | None | Unset): True when the load step created or changed user tables (`_dlt_*`
            tables are ignored).
        is_total_rows_extracted_partial (bool | Unset): True when a resource of this run was extracted without a row
            count (see `is_rows_extracted_unknown`): `total_rows_extracted` then covers only the resources that were
            counted, a lower bound. Default: False.
        is_total_rows_loaded_partial (bool | Unset): True when a table of this run was loaded without a row count (see
            `is_row_count_unknown`): `total_rows_loaded` then covers only the tables that were counted, a lower bound.
            Default: False.
        started_at (datetime.datetime | None | Unset): Start of the run from the dlt trace, UTC.
        total_bytes_loaded (int | Unset): Bytes that dlt prepared for loading in this run (size of the normalized
            files). dlt does not report per-row load counts, so this is set even when loading failed. Default: 0.
        total_rows_extracted (int | Unset): Rows written by the extract step, without SQL model items. Default: 0.
        total_rows_loaded (int | Unset): Rows that dlt prepared for loading in this run (normalized rows), without the
            tables a SQL model loaded, which dlt counts as one item each. dlt does not report per-row load counts, so this
            is set even when loading failed. Default: 0.
    """

    created_at: datetime.datetime
    id: UUID
    pipeline_name: str
    status: PipelineRunStatus | str
    updated_at: datetime.datetime
    dataset_name: None | str | Unset = UNSET
    destination_name: None | str | Unset = UNSET
    dlt_version: None | str | Unset = UNSET
    duration_ms: int | None | Unset = UNSET
    error_message: None | str | Unset = UNSET
    error_step: None | str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    has_schema_migration: bool | None | Unset = UNSET
    is_total_rows_extracted_partial: bool | Unset = False
    is_total_rows_loaded_partial: bool | Unset = False
    started_at: datetime.datetime | None | Unset = UNSET
    total_bytes_loaded: int | Unset = 0
    total_rows_extracted: int | Unset = 0
    total_rows_loaded: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_at = self.created_at.isoformat()

        id = str(self.id)

        pipeline_name = self.pipeline_name

        status: str
        if isinstance(self.status, PipelineRunStatus):
            status = self.status.value
        else:
            status = self.status

        updated_at = self.updated_at.isoformat()

        dataset_name: None | str | Unset
        if isinstance(self.dataset_name, Unset):
            dataset_name = UNSET
        else:
            dataset_name = self.dataset_name

        destination_name: None | str | Unset
        if isinstance(self.destination_name, Unset):
            destination_name = UNSET
        else:
            destination_name = self.destination_name

        dlt_version: None | str | Unset
        if isinstance(self.dlt_version, Unset):
            dlt_version = UNSET
        else:
            dlt_version = self.dlt_version

        duration_ms: int | None | Unset
        if isinstance(self.duration_ms, Unset):
            duration_ms = UNSET
        else:
            duration_ms = self.duration_ms

        error_message: None | str | Unset
        if isinstance(self.error_message, Unset):
            error_message = UNSET
        else:
            error_message = self.error_message

        error_step: None | str | Unset
        if isinstance(self.error_step, Unset):
            error_step = UNSET
        else:
            error_step = self.error_step

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        has_schema_migration: bool | None | Unset
        if isinstance(self.has_schema_migration, Unset):
            has_schema_migration = UNSET
        else:
            has_schema_migration = self.has_schema_migration

        is_total_rows_extracted_partial = self.is_total_rows_extracted_partial

        is_total_rows_loaded_partial = self.is_total_rows_loaded_partial

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        total_bytes_loaded = self.total_bytes_loaded

        total_rows_extracted = self.total_rows_extracted

        total_rows_loaded = self.total_rows_loaded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_at": created_at,
                "id": id,
                "pipeline_name": pipeline_name,
                "status": status,
                "updated_at": updated_at,
            }
        )
        if dataset_name is not UNSET:
            field_dict["dataset_name"] = dataset_name
        if destination_name is not UNSET:
            field_dict["destination_name"] = destination_name
        if dlt_version is not UNSET:
            field_dict["dlt_version"] = dlt_version
        if duration_ms is not UNSET:
            field_dict["duration_ms"] = duration_ms
        if error_message is not UNSET:
            field_dict["error_message"] = error_message
        if error_step is not UNSET:
            field_dict["error_step"] = error_step
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if has_schema_migration is not UNSET:
            field_dict["has_schema_migration"] = has_schema_migration
        if is_total_rows_extracted_partial is not UNSET:
            field_dict["is_total_rows_extracted_partial"] = (
                is_total_rows_extracted_partial
            )
        if is_total_rows_loaded_partial is not UNSET:
            field_dict["is_total_rows_loaded_partial"] = is_total_rows_loaded_partial
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if total_bytes_loaded is not UNSET:
            field_dict["total_bytes_loaded"] = total_bytes_loaded
        if total_rows_extracted is not UNSET:
            field_dict["total_rows_extracted"] = total_rows_extracted
        if total_rows_loaded is not UNSET:
            field_dict["total_rows_loaded"] = total_rows_loaded

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        id = UUID(d.pop("id"))

        pipeline_name = d.pop("pipeline_name")

        def _parse_status(data: object) -> PipelineRunStatus | str:
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_0 = PipelineRunStatus(data)

                return status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(PipelineRunStatus | str, data)

        status = _parse_status(d.pop("status"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_dataset_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        dataset_name = _parse_dataset_name(d.pop("dataset_name", UNSET))

        def _parse_destination_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        destination_name = _parse_destination_name(d.pop("destination_name", UNSET))

        def _parse_dlt_version(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        dlt_version = _parse_dlt_version(d.pop("dlt_version", UNSET))

        def _parse_duration_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_ms = _parse_duration_ms(d.pop("duration_ms", UNSET))

        def _parse_error_message(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error_message = _parse_error_message(d.pop("error_message", UNSET))

        def _parse_error_step(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error_step = _parse_error_step(d.pop("error_step", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        def _parse_has_schema_migration(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        has_schema_migration = _parse_has_schema_migration(
            d.pop("has_schema_migration", UNSET)
        )

        is_total_rows_extracted_partial = d.pop(
            "is_total_rows_extracted_partial", UNSET
        )

        is_total_rows_loaded_partial = d.pop("is_total_rows_loaded_partial", UNSET)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        total_bytes_loaded = d.pop("total_bytes_loaded", UNSET)

        total_rows_extracted = d.pop("total_rows_extracted", UNSET)

        total_rows_loaded = d.pop("total_rows_loaded", UNSET)

        pipeline_run_response = cls(
            created_at=created_at,
            id=id,
            pipeline_name=pipeline_name,
            status=status,
            updated_at=updated_at,
            dataset_name=dataset_name,
            destination_name=destination_name,
            dlt_version=dlt_version,
            duration_ms=duration_ms,
            error_message=error_message,
            error_step=error_step,
            finished_at=finished_at,
            has_schema_migration=has_schema_migration,
            is_total_rows_extracted_partial=is_total_rows_extracted_partial,
            is_total_rows_loaded_partial=is_total_rows_loaded_partial,
            started_at=started_at,
            total_bytes_loaded=total_bytes_loaded,
            total_rows_extracted=total_rows_extracted,
            total_rows_loaded=total_rows_loaded,
        )

        pipeline_run_response.additional_properties = d
        return pipeline_run_response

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
