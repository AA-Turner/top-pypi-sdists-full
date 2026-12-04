from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_connect_lead_result_outcome import EmailMarketingConnectLeadResultOutcome
from ..models.email_marketing_connect_lead_result_status import EmailMarketingConnectLeadResultStatus

T = TypeVar("T", bound="EmailMarketingConnectLeadResult")


@_attrs_define
class EmailMarketingConnectLeadResult:
    """
    Attributes:
        status (EmailMarketingConnectLeadResultStatus):
        lead_id (UUID):
        outcome (EmailMarketingConnectLeadResultOutcome):
    """

    status: EmailMarketingConnectLeadResultStatus
    lead_id: UUID
    outcome: EmailMarketingConnectLeadResultOutcome
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        lead_id = str(self.lead_id)

        outcome = self.outcome.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "lead_id": lead_id,
                "outcome": outcome,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = EmailMarketingConnectLeadResultStatus(d.pop("status"))

        lead_id = UUID(d.pop("lead_id"))

        outcome = EmailMarketingConnectLeadResultOutcome(d.pop("outcome"))

        email_marketing_connect_lead_result = cls(
            status=status,
            lead_id=lead_id,
            outcome=outcome,
        )

        email_marketing_connect_lead_result.additional_properties = d
        return email_marketing_connect_lead_result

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
