from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ops_alert_report_severity import OpsAlertReportSeverity
from ..types import UNSET, Unset

T = TypeVar("T", bound="OpsAlertReport")


@_attrs_define
class OpsAlertReport:
    """
    Attributes:
        marker (str):
        title (str): Must contain `marker`.
        severity (OpsAlertReportSeverity):
        body (str | Unset):  Default: ''.
        close_comment (str | Unset):  Default: ''.
        caller (str | Unset):  Default: ''.
        run_url (str | Unset):  Default: ''.
    """

    marker: str
    title: str
    severity: OpsAlertReportSeverity
    body: str | Unset = ""
    close_comment: str | Unset = ""
    caller: str | Unset = ""
    run_url: str | Unset = ""
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        marker = self.marker

        title = self.title

        severity = self.severity.value

        body = self.body

        close_comment = self.close_comment

        caller = self.caller

        run_url = self.run_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "marker": marker,
                "title": title,
                "severity": severity,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if close_comment is not UNSET:
            field_dict["close_comment"] = close_comment
        if caller is not UNSET:
            field_dict["caller"] = caller
        if run_url is not UNSET:
            field_dict["run_url"] = run_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        marker = d.pop("marker")

        title = d.pop("title")

        severity = OpsAlertReportSeverity(d.pop("severity"))

        body = d.pop("body", UNSET)

        close_comment = d.pop("close_comment", UNSET)

        caller = d.pop("caller", UNSET)

        run_url = d.pop("run_url", UNSET)

        ops_alert_report = cls(
            marker=marker,
            title=title,
            severity=severity,
            body=body,
            close_comment=close_comment,
            caller=caller,
            run_url=run_url,
        )

        ops_alert_report.additional_properties = d
        return ops_alert_report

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
