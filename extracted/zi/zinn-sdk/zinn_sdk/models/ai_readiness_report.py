from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_readiness_report_findings_item import AiReadinessReportFindingsItem


T = TypeVar("T", bound="AiReadinessReport")


@_attrs_define
class AiReadinessReport:
    """
    Attributes:
        version (int):
        url (str):
        score (int):
        free (bool):
        notes (list[str]):
        findings (list[AiReadinessReportFindingsItem]):
    """

    version: int
    url: str
    score: int
    free: bool
    notes: list[str]
    findings: list[AiReadinessReportFindingsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        url = self.url

        score = self.score

        free = self.free

        notes = self.notes

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "url": url,
                "score": score,
                "free": free,
                "notes": notes,
                "findings": findings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_readiness_report_findings_item import AiReadinessReportFindingsItem  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        url = d.pop("url")

        score = d.pop("score")

        free = d.pop("free")

        notes = cast(list[str], d.pop("notes"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = AiReadinessReportFindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        ai_readiness_report = cls(
            version=version,
            url=url,
            score=score,
            free=free,
            notes=notes,
            findings=findings,
        )

        ai_readiness_report.additional_properties = d
        return ai_readiness_report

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
