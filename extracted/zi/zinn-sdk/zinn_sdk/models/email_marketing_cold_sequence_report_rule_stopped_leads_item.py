from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_sequence_report_rule_stopped_leads_item_verdict import (
    EmailMarketingColdSequenceReportRuleStoppedLeadsItemVerdict,
)

T = TypeVar("T", bound="EmailMarketingColdSequenceReportRuleStoppedLeadsItem")


@_attrs_define
class EmailMarketingColdSequenceReportRuleStoppedLeadsItem:
    """
    Attributes:
        id (UUID):
        email (str):
        country (str): ZZ when no country was given.
        verdict (EmailMarketingColdSequenceReportRuleStoppedLeadsItemVerdict):
    """

    id: UUID
    email: str
    country: str
    verdict: EmailMarketingColdSequenceReportRuleStoppedLeadsItemVerdict
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        country = self.country

        verdict = self.verdict.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "country": country,
                "verdict": verdict,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        country = d.pop("country")

        verdict = EmailMarketingColdSequenceReportRuleStoppedLeadsItemVerdict(d.pop("verdict"))

        email_marketing_cold_sequence_report_rule_stopped_leads_item = cls(
            id=id,
            email=email,
            country=country,
            verdict=verdict,
        )

        email_marketing_cold_sequence_report_rule_stopped_leads_item.additional_properties = d
        return email_marketing_cold_sequence_report_rule_stopped_leads_item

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
