from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..models.external_run_exit_reason import ExternalRunExitReason
from ..models.finish_external_job_run_request_status import (
    FinishExternalJobRunRequestStatus,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.external_run_details import ExternalRunDetails


T = TypeVar("T", bound="FinishExternalJobRunRequest")


@_attrs_define
class FinishExternalJobRunRequest:
    """
    Attributes:
        finished_at (datetime.datetime): When the job's code ended. The run's duration is the time from `started_at` to
            `finished_at`.
        status (FinishExternalJobRunRequestStatus): How the run ended, as the external runner decided.
        exit_code (int | None | Unset): The exit code of the job, when the external runner has one. dltHub derives the
            exit reason from it when `exit_reason` is not set.
        exit_reason (ExternalRunExitReason | None | Unset): Why a failed or cancelled run ended, as the external runner
            decided: `system` when its own infrastructure failed, `timeout` when it stopped the job at its timeout. Ignored
            for a completed run.
        external_details (ExternalRunDetails | None | Unset): Merged into the start report's, at most 16 KB together;
            shown and never billed. `error` says why a failed run failed.
        started_at (datetime.datetime | None | Unset): When the external runner started the job's code; may be before
            the start report. Without it, the run starts with its start report.
    """

    finished_at: datetime.datetime
    status: FinishExternalJobRunRequestStatus
    exit_code: int | None | Unset = UNSET
    exit_reason: ExternalRunExitReason | None | Unset = UNSET
    external_details: ExternalRunDetails | None | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        finished_at = self.finished_at.isoformat()

        status = self.status.value

        exit_code: int | None | Unset
        if isinstance(self.exit_code, Unset):
            exit_code = UNSET
        else:
            exit_code = self.exit_code

        exit_reason: None | str | Unset
        if isinstance(self.exit_reason, Unset):
            exit_reason = UNSET
        elif isinstance(self.exit_reason, ExternalRunExitReason):
            exit_reason = self.exit_reason.value
        else:
            exit_reason = self.exit_reason

        external_details: dict[str, Any] | None | Unset
        if isinstance(self.external_details, Unset):
            external_details = UNSET
        elif isinstance(self.external_details, ExternalRunDetails):
            external_details = self.external_details.to_dict()
        else:
            external_details = self.external_details

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "finished_at": finished_at,
                "status": status,
            }
        )
        if exit_code is not UNSET:
            field_dict["exit_code"] = exit_code
        if exit_reason is not UNSET:
            field_dict["exit_reason"] = exit_reason
        if external_details is not UNSET:
            field_dict["external_details"] = external_details
        if started_at is not UNSET:
            field_dict["started_at"] = started_at

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        d = dict(src_dict)
        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        status = FinishExternalJobRunRequestStatus(d.pop("status"))

        def _parse_exit_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        exit_code = _parse_exit_code(d.pop("exit_code", UNSET))

        def _parse_exit_reason(data: object) -> ExternalRunExitReason | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                exit_reason_type_0 = ExternalRunExitReason(data)

                return exit_reason_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExternalRunExitReason | None | Unset, data)

        exit_reason = _parse_exit_reason(d.pop("exit_reason", UNSET))

        def _parse_external_details(data: object) -> ExternalRunDetails | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                external_details_type_0 = ExternalRunDetails.from_dict(data)

                return external_details_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExternalRunDetails | None | Unset, data)

        external_details = _parse_external_details(d.pop("external_details", UNSET))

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

        finish_external_job_run_request = cls(
            finished_at=finished_at,
            status=status,
            exit_code=exit_code,
            exit_reason=exit_reason,
            external_details=external_details,
            started_at=started_at,
        )

        finish_external_job_run_request.additional_properties = d
        return finish_external_job_run_request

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
