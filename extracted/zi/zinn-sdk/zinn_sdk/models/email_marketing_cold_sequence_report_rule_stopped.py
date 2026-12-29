from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_cold_sequence_report_rule_stopped_leads_item import (
        EmailMarketingColdSequenceReportRuleStoppedLeadsItem,
    )


T = TypeVar("T", bound="EmailMarketingColdSequenceReportRuleStopped")


@_attrs_define
class EmailMarketingColdSequenceReportRuleStopped:
    """Leads this sequence stopped because of the rule for their country. Import them again with the right country and
    enrol them again: they continue where they stopped.

        Attributes:
            count (int):
            leads (list[EmailMarketingColdSequenceReportRuleStoppedLeadsItem]): The first 50 of them.
    """

    count: int
    leads: list[EmailMarketingColdSequenceReportRuleStoppedLeadsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        leads = []
        for leads_item_data in self.leads:
            leads_item = leads_item_data.to_dict()
            leads.append(leads_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "leads": leads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_sequence_report_rule_stopped_leads_item import (
            EmailMarketingColdSequenceReportRuleStoppedLeadsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        count = d.pop("count")

        leads = []
        _leads = d.pop("leads")
        for leads_item_data in _leads:
            leads_item = EmailMarketingColdSequenceReportRuleStoppedLeadsItem.from_dict(leads_item_data)

            leads.append(leads_item)

        email_marketing_cold_sequence_report_rule_stopped = cls(
            count=count,
            leads=leads,
        )

        email_marketing_cold_sequence_report_rule_stopped.additional_properties = d
        return email_marketing_cold_sequence_report_rule_stopped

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
