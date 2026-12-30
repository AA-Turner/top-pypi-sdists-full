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

T = TypeVar("T", bound="RecentPipelineRunResponse")


@_attrs_define
class RecentPipelineRunResponse:
    """
    Attributes:
        id (UUID):
        pipeline_name (str):
        status (PipelineRunStatus | str):
        destination_name (None | str | Unset):
        duration_ms (int | None | Unset):
        is_total_rows_loaded_partial (bool | Unset):  Default: False.
        started_at (datetime.datetime | None | Unset):
        total_rows_loaded (int | Unset):  Default: 0.
    """

    id: UUID
    pipeline_name: str
    status: PipelineRunStatus | str
    destination_name: None | str | Unset = UNSET
    duration_ms: int | None | Unset = UNSET
    is_total_rows_loaded_partial: bool | Unset = False
    started_at: datetime.datetime | None | Unset = UNSET
    total_rows_loaded: int | Unset = 0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        pipeline_name = self.pipeline_name

        status: str
        if isinstance(self.status, PipelineRunStatus):
            status = self.status.value
        else:
            status = self.status

        destination_name: None | str | Unset
        if isinstance(self.destination_name, Unset):
            destination_name = UNSET
        else:
            destination_name = self.destination_name

        duration_ms: int | None | Unset
        if isinstance(self.duration_ms, Unset):
            duration_ms = UNSET
        else:
            duration_ms = self.duration_ms

        is_total_rows_loaded_partial = self.is_total_rows_loaded_partial

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        total_rows_loaded = self.total_rows_loaded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "pipeline_name": pipeline_name,
                "status": status,
            }
        )
        if destination_name is not UNSET:
            field_dict["destination_name"] = destination_name
        if duration_ms is not UNSET:
            field_dict["duration_ms"] = duration_ms
        if is_total_rows_loaded_partial is not UNSET:
            field_dict["is_total_rows_loaded_partial"] = is_total_rows_loaded_partial
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if total_rows_loaded is not UNSET:
            field_dict["total_rows_loaded"] = total_rows_loaded

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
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

        def _parse_destination_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        destination_name = _parse_destination_name(d.pop("destination_name", UNSET))

        def _parse_duration_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_ms = _parse_duration_ms(d.pop("duration_ms", UNSET))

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

        total_rows_loaded = d.pop("total_rows_loaded", UNSET)

        recent_pipeline_run_response = cls(
            id=id,
            pipeline_name=pipeline_name,
            status=status,
            destination_name=destination_name,
            duration_ms=duration_ms,
            is_total_rows_loaded_partial=is_total_rows_loaded_partial,
            started_at=started_at,
            total_rows_loaded=total_rows_loaded,
        )

        recent_pipeline_run_response.additional_properties = d
        return recent_pipeline_run_response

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
