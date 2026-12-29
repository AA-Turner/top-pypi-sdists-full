from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_sequence_report_enrolments import EmailMarketingColdSequenceReportEnrolments
    from ..models.email_marketing_cold_sequence_report_rule_stopped import EmailMarketingColdSequenceReportRuleStopped
    from ..models.email_marketing_cold_sequence_report_steps_item import EmailMarketingColdSequenceReportStepsItem


T = TypeVar("T", bound="EmailMarketingColdSequenceReport")


@_attrs_define
class EmailMarketingColdSequenceReport:
    """
    Attributes:
        sequence_id (UUID):
        enrolments (EmailMarketingColdSequenceReportEnrolments):
        steps (list[EmailMarketingColdSequenceReportStepsItem]):
        rule_stopped (EmailMarketingColdSequenceReportRuleStopped | Unset): Leads this sequence stopped because of the
            rule for their country. Import them again with the right country and enrol them again: they continue where they
            stopped.
    """

    sequence_id: UUID
    enrolments: EmailMarketingColdSequenceReportEnrolments
    steps: list[EmailMarketingColdSequenceReportStepsItem]
    rule_stopped: EmailMarketingColdSequenceReportRuleStopped | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sequence_id = str(self.sequence_id)

        enrolments = self.enrolments.to_dict()

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        rule_stopped: dict[str, Any] | Unset = UNSET
        if not isinstance(self.rule_stopped, Unset):
            rule_stopped = self.rule_stopped.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sequence_id": sequence_id,
                "enrolments": enrolments,
                "steps": steps,
            }
        )
        if rule_stopped is not UNSET:
            field_dict["rule_stopped"] = rule_stopped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_sequence_report_enrolments import EmailMarketingColdSequenceReportEnrolments  # noqa: PLC0415
        from ..models.email_marketing_cold_sequence_report_rule_stopped import (
            EmailMarketingColdSequenceReportRuleStopped,  # noqa: PLC0415
        )
        from ..models.email_marketing_cold_sequence_report_steps_item import EmailMarketingColdSequenceReportStepsItem  # noqa: PLC0415

        d = dict(src_dict)
        sequence_id = UUID(d.pop("sequence_id"))

        enrolments = EmailMarketingColdSequenceReportEnrolments.from_dict(d.pop("enrolments"))

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = EmailMarketingColdSequenceReportStepsItem.from_dict(steps_item_data)

            steps.append(steps_item)

        _rule_stopped = d.pop("rule_stopped", UNSET)
        rule_stopped: EmailMarketingColdSequenceReportRuleStopped | Unset
        if isinstance(_rule_stopped, Unset):
            rule_stopped = UNSET
        else:
            rule_stopped = EmailMarketingColdSequenceReportRuleStopped.from_dict(_rule_stopped)

        email_marketing_cold_sequence_report = cls(
            sequence_id=sequence_id,
            enrolments=enrolments,
            steps=steps,
            rule_stopped=rule_stopped,
        )

        email_marketing_cold_sequence_report.additional_properties = d
        return email_marketing_cold_sequence_report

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
