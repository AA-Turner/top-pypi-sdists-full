from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_ai_readiness_fix_applied_item import SiteAiReadinessFixAppliedItem
    from ..models.site_ai_readiness_fix_findings_item import SiteAiReadinessFixFindingsItem
    from ..models.site_ai_readiness_fix_plan import SiteAiReadinessFixPlan


T = TypeVar("T", bound="SiteAiReadinessFix")


@_attrs_define
class SiteAiReadinessFix:
    """
    Attributes:
        applied (list[SiteAiReadinessFixAppliedItem]):
        score_before (int):
        score_after (int):
        findings (list[SiteAiReadinessFixFindingsItem]):
        plan (SiteAiReadinessFixPlan):
    """

    applied: list[SiteAiReadinessFixAppliedItem]
    score_before: int
    score_after: int
    findings: list[SiteAiReadinessFixFindingsItem]
    plan: SiteAiReadinessFixPlan
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        applied = []
        for applied_item_data in self.applied:
            applied_item = applied_item_data.to_dict()
            applied.append(applied_item)

        score_before = self.score_before

        score_after = self.score_after

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        plan = self.plan.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "applied": applied,
                "score_before": score_before,
                "score_after": score_after,
                "findings": findings,
                "plan": plan,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ai_readiness_fix_applied_item import SiteAiReadinessFixAppliedItem  # noqa: PLC0415
        from ..models.site_ai_readiness_fix_findings_item import SiteAiReadinessFixFindingsItem  # noqa: PLC0415
        from ..models.site_ai_readiness_fix_plan import SiteAiReadinessFixPlan  # noqa: PLC0415

        d = dict(src_dict)
        applied = []
        _applied = d.pop("applied")
        for applied_item_data in _applied:
            applied_item = SiteAiReadinessFixAppliedItem.from_dict(applied_item_data)

            applied.append(applied_item)

        score_before = d.pop("score_before")

        score_after = d.pop("score_after")

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = SiteAiReadinessFixFindingsItem.from_dict(findings_item_data)

            findings.append(findings_item)

        plan = SiteAiReadinessFixPlan.from_dict(d.pop("plan"))

        site_ai_readiness_fix = cls(
            applied=applied,
            score_before=score_before,
            score_after=score_after,
            findings=findings,
            plan=plan,
        )

        site_ai_readiness_fix.additional_properties = d
        return site_ai_readiness_fix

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
