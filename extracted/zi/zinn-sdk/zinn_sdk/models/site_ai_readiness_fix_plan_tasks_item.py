from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_ai_readiness_fix_plan_tasks_item_kind import SiteAiReadinessFixPlanTasksItemKind

T = TypeVar("T", bound="SiteAiReadinessFixPlanTasksItem")


@_attrs_define
class SiteAiReadinessFixPlanTasksItem:
    """
    Attributes:
        finding_id (str):
        severity (str):
        what (str):
        where (str):
        kind (SiteAiReadinessFixPlanTasksItemKind):
        target (str):
        instruction (str):
        reason (str):
        fixed_when (str):
        recheck (str):
    """

    finding_id: str
    severity: str
    what: str
    where: str
    kind: SiteAiReadinessFixPlanTasksItemKind
    target: str
    instruction: str
    reason: str
    fixed_when: str
    recheck: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        finding_id = self.finding_id

        severity = self.severity

        what = self.what

        where = self.where

        kind = self.kind.value

        target = self.target

        instruction = self.instruction

        reason = self.reason

        fixed_when = self.fixed_when

        recheck = self.recheck

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "finding_id": finding_id,
                "severity": severity,
                "what": what,
                "where": where,
                "kind": kind,
                "target": target,
                "instruction": instruction,
                "reason": reason,
                "fixed_when": fixed_when,
                "recheck": recheck,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        finding_id = d.pop("finding_id")

        severity = d.pop("severity")

        what = d.pop("what")

        where = d.pop("where")

        kind = SiteAiReadinessFixPlanTasksItemKind(d.pop("kind"))

        target = d.pop("target")

        instruction = d.pop("instruction")

        reason = d.pop("reason")

        fixed_when = d.pop("fixed_when")

        recheck = d.pop("recheck")

        site_ai_readiness_fix_plan_tasks_item = cls(
            finding_id=finding_id,
            severity=severity,
            what=what,
            where=where,
            kind=kind,
            target=target,
            instruction=instruction,
            reason=reason,
            fixed_when=fixed_when,
            recheck=recheck,
        )

        site_ai_readiness_fix_plan_tasks_item.additional_properties = d
        return site_ai_readiness_fix_plan_tasks_item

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
