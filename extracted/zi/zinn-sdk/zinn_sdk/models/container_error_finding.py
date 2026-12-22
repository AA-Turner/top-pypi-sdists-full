from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_error_finding_code import ContainerErrorFindingCode
from ..models.container_error_finding_severity import ContainerErrorFindingSeverity

T = TypeVar("T", bound="ContainerErrorFinding")


@_attrs_define
class ContainerErrorFinding:
    """
    Attributes:
        code (ContainerErrorFindingCode):
        severity (ContainerErrorFindingSeverity):
        count (int):
        sample (str): The first matching line of the app's own output (cut at 240 characters); for `edge_5xx` "errors /
            requests", for `crash_restart` the pod name.
    """

    code: ContainerErrorFindingCode
    severity: ContainerErrorFindingSeverity
    count: int
    sample: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        severity = self.severity.value

        count = self.count

        sample = self.sample

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "count": count,
                "sample": sample,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = ContainerErrorFindingCode(d.pop("code"))

        severity = ContainerErrorFindingSeverity(d.pop("severity"))

        count = d.pop("count")

        sample = d.pop("sample")

        container_error_finding = cls(
            code=code,
            severity=severity,
            count=count,
            sample=sample,
        )

        container_error_finding.additional_properties = d
        return container_error_finding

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
