from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ExternalRunDetails")


@_attrs_define
class ExternalRunDetails:
    """
    Attributes:
        error (None | str | Unset): Why the run failed, as the external runner reported it.
        job_run_url (None | str | Unset): The run's page on the external runner.
        logs_url (None | str | Unset): The run's logs on the external runner.
    """

    error: None | str | Unset = UNSET
    job_run_url: None | str | Unset = UNSET
    logs_url: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        error: None | str | Unset
        if isinstance(self.error, Unset):
            error = UNSET
        else:
            error = self.error

        job_run_url: None | str | Unset
        if isinstance(self.job_run_url, Unset):
            job_run_url = UNSET
        else:
            job_run_url = self.job_run_url

        logs_url: None | str | Unset
        if isinstance(self.logs_url, Unset):
            logs_url = UNSET
        else:
            logs_url = self.logs_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if error is not UNSET:
            field_dict["error"] = error
        if job_run_url is not UNSET:
            field_dict["job_run_url"] = job_run_url
        if logs_url is not UNSET:
            field_dict["logs_url"] = logs_url

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)

        def _parse_error(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error = _parse_error(d.pop("error", UNSET))

        def _parse_job_run_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        job_run_url = _parse_job_run_url(d.pop("job_run_url", UNSET))

        def _parse_logs_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        logs_url = _parse_logs_url(d.pop("logs_url", UNSET))

        external_run_details = cls(
            error=error,
            job_run_url=job_run_url,
            logs_url=logs_url,
        )

        external_run_details.additional_properties = d
        return external_run_details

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
