from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_readiness_report_findings_item_fix_handler import AiReadinessReportFindingsItemFixHandler

T = TypeVar("T", bound="AiReadinessReportFindingsItemFix")


@_attrs_define
class AiReadinessReportFindingsItemFix:
    """
    Attributes:
        steps (list[str]):
        fixed_when (str):
        handler (AiReadinessReportFindingsItemFixHandler):
        cannot_reason (str):
    """

    steps: list[str]
    fixed_when: str
    handler: AiReadinessReportFindingsItemFixHandler
    cannot_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        steps = self.steps

        fixed_when = self.fixed_when

        handler = self.handler.value

        cannot_reason = self.cannot_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "steps": steps,
                "fixed_when": fixed_when,
                "handler": handler,
                "cannot_reason": cannot_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        steps = cast(list[str], d.pop("steps"))

        fixed_when = d.pop("fixed_when")

        handler = AiReadinessReportFindingsItemFixHandler(d.pop("handler"))

        cannot_reason = d.pop("cannot_reason")

        ai_readiness_report_findings_item_fix = cls(
            steps=steps,
            fixed_when=fixed_when,
            handler=handler,
            cannot_reason=cannot_reason,
        )

        ai_readiness_report_findings_item_fix.additional_properties = d
        return ai_readiness_report_findings_item_fix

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
