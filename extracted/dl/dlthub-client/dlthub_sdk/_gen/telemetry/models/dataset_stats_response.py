from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pipeline_run_status import PipelineRunStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.recent_pipeline_run_response import RecentPipelineRunResponse


T = TypeVar("T", bound="DatasetStatsResponse")


@_attrs_define
class DatasetStatsResponse:
    """
    Attributes:
        dataset_name (str): Name of the dataset, across destinations.
        distinct_pipeline_count (int): Number of distinct pipelines that ran into this dataset in the range.
        schema_migration_count (int): Runs in the range with `has_schema_migration`.
        succeeded_pipeline_run_count (int): Pipeline runs in the range with status `succeeded`.
        success_ratio (float): Succeeded ÷ total, from 0 to 1.
        total_bytes_loaded (int): Sum of normalized bytes (size of the normalized files) over succeeded runs in the time
            range.
        total_pipeline_run_count (int): Pipeline runs in the range.
        total_rows_loaded (int): Sum of normalized rows over succeeded runs in the time range.
        average_duration_ms (int | None | Unset): Mean `duration_ms` in the range, rounded; `null` when no run has a
            duration.
        latest_destination_name (None | str | Unset): Destination of the most recent pipeline run in the time range.
        latest_pipeline_name (None | str | Unset): Pipeline of the most recent pipeline run in the time range.
        latest_pipeline_run_at (datetime.datetime | None | Unset): When the most recent pipeline run in the time range
            started.
        latest_pipeline_run_id (None | Unset | UUID): ID of the most recent pipeline run in the time range.
        latest_status (None | PipelineRunStatus | str | Unset): Status of the most recent pipeline run in the time
            range.
        recent_pipeline_runs (list[RecentPipelineRunResponse] | None | Unset): The dataset's newest runs in the time
            range, newest first. Included only when `recent_pipeline_runs_limit` is requested; null otherwise.
        table_count (int | Unset): Distinct user tables ever seen in a dataset of this name (all time, `_dlt_*`
            excluded). Default: 0.
    """

    dataset_name: str
    distinct_pipeline_count: int
    schema_migration_count: int
    succeeded_pipeline_run_count: int
    success_ratio: float
    total_bytes_loaded: int
    total_pipeline_run_count: int
    total_rows_loaded: int
    average_duration_ms: int | None | Unset = UNSET
    latest_destination_name: None | str | Unset = UNSET
    latest_pipeline_name: None | str | Unset = UNSET
    latest_pipeline_run_at: datetime.datetime | None | Unset = UNSET
    latest_pipeline_run_id: None | Unset | UUID = UNSET
    latest_status: None | PipelineRunStatus | str | Unset = UNSET
    recent_pipeline_runs: list[RecentPipelineRunResponse] | None | Unset = UNSET
    table_count: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dataset_name = self.dataset_name

        distinct_pipeline_count = self.distinct_pipeline_count

        schema_migration_count = self.schema_migration_count

        succeeded_pipeline_run_count = self.succeeded_pipeline_run_count

        success_ratio = self.success_ratio

        total_bytes_loaded = self.total_bytes_loaded

        total_pipeline_run_count = self.total_pipeline_run_count

        total_rows_loaded = self.total_rows_loaded

        average_duration_ms: int | None | Unset
        if isinstance(self.average_duration_ms, Unset):
            average_duration_ms = UNSET
        else:
            average_duration_ms = self.average_duration_ms

        latest_destination_name: None | str | Unset
        if isinstance(self.latest_destination_name, Unset):
            latest_destination_name = UNSET
        else:
            latest_destination_name = self.latest_destination_name

        latest_pipeline_name: None | str | Unset
        if isinstance(self.latest_pipeline_name, Unset):
            latest_pipeline_name = UNSET
        else:
            latest_pipeline_name = self.latest_pipeline_name

        latest_pipeline_run_at: None | str | Unset
        if isinstance(self.latest_pipeline_run_at, Unset):
            latest_pipeline_run_at = UNSET
        elif isinstance(self.latest_pipeline_run_at, datetime.datetime):
            latest_pipeline_run_at = self.latest_pipeline_run_at.isoformat()
        else:
            latest_pipeline_run_at = self.latest_pipeline_run_at

        latest_pipeline_run_id: None | str | Unset
        if isinstance(self.latest_pipeline_run_id, Unset):
            latest_pipeline_run_id = UNSET
        elif isinstance(self.latest_pipeline_run_id, UUID):
            latest_pipeline_run_id = str(self.latest_pipeline_run_id)
        else:
            latest_pipeline_run_id = self.latest_pipeline_run_id

        latest_status: None | str | Unset
        if isinstance(self.latest_status, Unset):
            latest_status = UNSET
        elif isinstance(self.latest_status, PipelineRunStatus):
            latest_status = self.latest_status.value
        else:
            latest_status = self.latest_status

        recent_pipeline_runs: list[dict[str, Any]] | None | Unset
        if isinstance(self.recent_pipeline_runs, Unset):
            recent_pipeline_runs = UNSET
        elif isinstance(self.recent_pipeline_runs, list):
            recent_pipeline_runs = []
            for recent_pipeline_runs_type_0_item_data in self.recent_pipeline_runs:
                recent_pipeline_runs_type_0_item = (
                    recent_pipeline_runs_type_0_item_data.to_dict()
                )
                recent_pipeline_runs.append(recent_pipeline_runs_type_0_item)

        else:
            recent_pipeline_runs = self.recent_pipeline_runs

        table_count = self.table_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dataset_name": dataset_name,
                "distinct_pipeline_count": distinct_pipeline_count,
                "schema_migration_count": schema_migration_count,
                "succeeded_pipeline_run_count": succeeded_pipeline_run_count,
                "success_ratio": success_ratio,
                "total_bytes_loaded": total_bytes_loaded,
                "total_pipeline_run_count": total_pipeline_run_count,
                "total_rows_loaded": total_rows_loaded,
            }
        )
        if average_duration_ms is not UNSET:
            field_dict["average_duration_ms"] = average_duration_ms
        if latest_destination_name is not UNSET:
            field_dict["latest_destination_name"] = latest_destination_name
        if latest_pipeline_name is not UNSET:
            field_dict["latest_pipeline_name"] = latest_pipeline_name
        if latest_pipeline_run_at is not UNSET:
            field_dict["latest_pipeline_run_at"] = latest_pipeline_run_at
        if latest_pipeline_run_id is not UNSET:
            field_dict["latest_pipeline_run_id"] = latest_pipeline_run_id
        if latest_status is not UNSET:
            field_dict["latest_status"] = latest_status
        if recent_pipeline_runs is not UNSET:
            field_dict["recent_pipeline_runs"] = recent_pipeline_runs
        if table_count is not UNSET:
            field_dict["table_count"] = table_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.recent_pipeline_run_response import (
            RecentPipelineRunResponse,  # noqa: PLC0415
        )

        d = dict(src_dict)
        dataset_name = d.pop("dataset_name")

        distinct_pipeline_count = d.pop("distinct_pipeline_count")

        schema_migration_count = d.pop("schema_migration_count")

        succeeded_pipeline_run_count = d.pop("succeeded_pipeline_run_count")

        success_ratio = d.pop("success_ratio")

        total_bytes_loaded = d.pop("total_bytes_loaded")

        total_pipeline_run_count = d.pop("total_pipeline_run_count")

        total_rows_loaded = d.pop("total_rows_loaded")

        def _parse_average_duration_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        average_duration_ms = _parse_average_duration_ms(
            d.pop("average_duration_ms", UNSET)
        )

        def _parse_latest_destination_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        latest_destination_name = _parse_latest_destination_name(
            d.pop("latest_destination_name", UNSET)
        )

        def _parse_latest_pipeline_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        latest_pipeline_name = _parse_latest_pipeline_name(
            d.pop("latest_pipeline_name", UNSET)
        )

        def _parse_latest_pipeline_run_at(
            data: object,
        ) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                latest_pipeline_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return latest_pipeline_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        latest_pipeline_run_at = _parse_latest_pipeline_run_at(
            d.pop("latest_pipeline_run_at", UNSET)
        )

        def _parse_latest_pipeline_run_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                latest_pipeline_run_id_type_0 = UUID(data)

                return latest_pipeline_run_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        latest_pipeline_run_id = _parse_latest_pipeline_run_id(
            d.pop("latest_pipeline_run_id", UNSET)
        )

        def _parse_latest_status(
            data: object,
        ) -> None | PipelineRunStatus | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                latest_status_type_0 = PipelineRunStatus(data)

                return latest_status_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PipelineRunStatus | str | Unset, data)

        latest_status = _parse_latest_status(d.pop("latest_status", UNSET))

        def _parse_recent_pipeline_runs(
            data: object,
        ) -> list[RecentPipelineRunResponse] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                recent_pipeline_runs_type_0 = []
                _recent_pipeline_runs_type_0 = data
                for (
                    recent_pipeline_runs_type_0_item_data
                ) in _recent_pipeline_runs_type_0:
                    recent_pipeline_runs_type_0_item = (
                        RecentPipelineRunResponse.from_dict(
                            recent_pipeline_runs_type_0_item_data
                        )
                    )

                    recent_pipeline_runs_type_0.append(recent_pipeline_runs_type_0_item)

                return recent_pipeline_runs_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[RecentPipelineRunResponse] | None | Unset, data)

        recent_pipeline_runs = _parse_recent_pipeline_runs(
            d.pop("recent_pipeline_runs", UNSET)
        )

        table_count = d.pop("table_count", UNSET)

        dataset_stats_response = cls(
            dataset_name=dataset_name,
            distinct_pipeline_count=distinct_pipeline_count,
            schema_migration_count=schema_migration_count,
            succeeded_pipeline_run_count=succeeded_pipeline_run_count,
            success_ratio=success_ratio,
            total_bytes_loaded=total_bytes_loaded,
            total_pipeline_run_count=total_pipeline_run_count,
            total_rows_loaded=total_rows_loaded,
            average_duration_ms=average_duration_ms,
            latest_destination_name=latest_destination_name,
            latest_pipeline_name=latest_pipeline_name,
            latest_pipeline_run_at=latest_pipeline_run_at,
            latest_pipeline_run_id=latest_pipeline_run_id,
            latest_status=latest_status,
            recent_pipeline_runs=recent_pipeline_runs,
            table_count=table_count,
        )

        dataset_stats_response.additional_properties = d
        return dataset_stats_response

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
