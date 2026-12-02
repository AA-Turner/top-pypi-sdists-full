from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ops_digest_report_kind import OpsDigestReportKind
from ..models.ops_digest_report_severity import OpsDigestReportSeverity
from ..types import UNSET, Unset

T = TypeVar("T", bound="OpsDigestReport")


@_attrs_define
class OpsDigestReport:
    """
    Attributes:
        kind (OpsDigestReportKind):
        severity (OpsDigestReportSeverity):
        title (str):
        body (str):
        workflow_run_url (str | Unset):
        emailed (bool | Unset):  Default: False.
    """

    kind: OpsDigestReportKind
    severity: OpsDigestReportSeverity
    title: str
    body: str
    workflow_run_url: str | Unset = UNSET
    emailed: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        severity = self.severity.value

        title = self.title

        body = self.body

        workflow_run_url = self.workflow_run_url

        emailed = self.emailed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "severity": severity,
                "title": title,
                "body": body,
            }
        )
        if workflow_run_url is not UNSET:
            field_dict["workflow_run_url"] = workflow_run_url
        if emailed is not UNSET:
            field_dict["emailed"] = emailed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = OpsDigestReportKind(d.pop("kind"))

        severity = OpsDigestReportSeverity(d.pop("severity"))

        title = d.pop("title")

        body = d.pop("body")

        workflow_run_url = d.pop("workflow_run_url", UNSET)

        emailed = d.pop("emailed", UNSET)

        ops_digest_report = cls(
            kind=kind,
            severity=severity,
            title=title,
            body=body,
            workflow_run_url=workflow_run_url,
            emailed=emailed,
        )

        ops_digest_report.additional_properties = d
        return ops_digest_report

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
