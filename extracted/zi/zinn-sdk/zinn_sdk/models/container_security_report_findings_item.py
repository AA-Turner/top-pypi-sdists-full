from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_security_report_findings_item_code import ContainerSecurityReportFindingsItemCode
from ..models.container_security_report_findings_item_severity import ContainerSecurityReportFindingsItemSeverity

T = TypeVar("T", bound="ContainerSecurityReportFindingsItem")


@_attrs_define
class ContainerSecurityReportFindingsItem:
    """
    Attributes:
        code (ContainerSecurityReportFindingsItemCode):
        severity (ContainerSecurityReportFindingsItemSeverity):
        detail (str): The path, cookie or header concerned.
    """

    code: ContainerSecurityReportFindingsItemCode
    severity: ContainerSecurityReportFindingsItemSeverity
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        severity = self.severity.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = ContainerSecurityReportFindingsItemCode(d.pop("code"))

        severity = ContainerSecurityReportFindingsItemSeverity(d.pop("severity"))

        detail = d.pop("detail")

        container_security_report_findings_item = cls(
            code=code,
            severity=severity,
            detail=detail,
        )

        container_security_report_findings_item.additional_properties = d
        return container_security_report_findings_item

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
