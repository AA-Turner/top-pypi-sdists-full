from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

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
        finished_at (datetime.datetime): When the external runner ended the run.
        status (FinishExternalJobRunRequestStatus): How the run ended, as the external runner decided.
        external_details (ExternalRunDetails | None | Unset): Merged into the start report's, at most 16 KB together;
            shown and never billed. `error` says why a failed run failed.
    """

    finished_at: datetime.datetime
    status: FinishExternalJobRunRequestStatus
    external_details: ExternalRunDetails | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        finished_at = self.finished_at.isoformat()

        status = self.status.value

        external_details: dict[str, Any] | None | Unset
        if isinstance(self.external_details, Unset):
            external_details = UNSET
        elif isinstance(self.external_details, ExternalRunDetails):
            external_details = self.external_details.to_dict()
        else:
            external_details = self.external_details

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "finished_at": finished_at,
                "status": status,
            }
        )
        if external_details is not UNSET:
            field_dict["external_details"] = external_details

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.external_run_details import ExternalRunDetails  # noqa: PLC0415

        d = dict(src_dict)
        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        status = FinishExternalJobRunRequestStatus(d.pop("status"))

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

        finish_external_job_run_request = cls(
            finished_at=finished_at,
            status=status,
            external_details=external_details,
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
