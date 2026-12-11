from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_readiness_report_findings_item_severity import AiReadinessReportFindingsItemSeverity
from ..models.ai_readiness_report_findings_item_status import AiReadinessReportFindingsItemStatus

if TYPE_CHECKING:
    from ..models.ai_readiness_report_findings_item_fix import AiReadinessReportFindingsItemFix
    from ..models.ai_readiness_report_findings_item_where import AiReadinessReportFindingsItemWhere


T = TypeVar("T", bound="AiReadinessReportFindingsItem")


@_attrs_define
class AiReadinessReportFindingsItem:
    """
    Attributes:
        id (str):
        group (str):
        severity (AiReadinessReportFindingsItemSeverity):
        status (AiReadinessReportFindingsItemStatus):
        what (str):
        evidence (str):
        recheck (str):
        where (AiReadinessReportFindingsItemWhere):
        fix (AiReadinessReportFindingsItemFix):
    """

    id: str
    group: str
    severity: AiReadinessReportFindingsItemSeverity
    status: AiReadinessReportFindingsItemStatus
    what: str
    evidence: str
    recheck: str
    where: AiReadinessReportFindingsItemWhere
    fix: AiReadinessReportFindingsItemFix
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        group = self.group

        severity = self.severity.value

        status = self.status.value

        what = self.what

        evidence = self.evidence

        recheck = self.recheck

        where = self.where.to_dict()

        fix = self.fix.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "group": group,
                "severity": severity,
                "status": status,
                "what": what,
                "evidence": evidence,
                "recheck": recheck,
                "where": where,
                "fix": fix,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_readiness_report_findings_item_fix import AiReadinessReportFindingsItemFix  # noqa: PLC0415
        from ..models.ai_readiness_report_findings_item_where import AiReadinessReportFindingsItemWhere  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        group = d.pop("group")

        severity = AiReadinessReportFindingsItemSeverity(d.pop("severity"))

        status = AiReadinessReportFindingsItemStatus(d.pop("status"))

        what = d.pop("what")

        evidence = d.pop("evidence")

        recheck = d.pop("recheck")

        where = AiReadinessReportFindingsItemWhere.from_dict(d.pop("where"))

        fix = AiReadinessReportFindingsItemFix.from_dict(d.pop("fix"))

        ai_readiness_report_findings_item = cls(
            id=id,
            group=group,
            severity=severity,
            status=status,
            what=what,
            evidence=evidence,
            recheck=recheck,
            where=where,
            fix=fix,
        )

        ai_readiness_report_findings_item.additional_properties = d
        return ai_readiness_report_findings_item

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
