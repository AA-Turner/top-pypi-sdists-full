from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="JobResultTraceResponse")


@_attrs_define
class JobResultTraceResponse:
    """
    Attributes:
        job_ref (str): The job that declared the result.
        type_ (str): The result type, `job.{category}.{name}`; `job.background_agent.{name}` for an agent.
    """

    job_ref: str
    type_: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        job_ref = self.job_ref

        type_ = self.type_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "job_ref": job_ref,
                "type": type_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        job_ref = d.pop("job_ref")

        type_ = d.pop("type")

        job_result_trace_response = cls(
            job_ref=job_ref,
            type_=type_,
        )

        job_result_trace_response.additional_properties = d
        return job_result_trace_response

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
