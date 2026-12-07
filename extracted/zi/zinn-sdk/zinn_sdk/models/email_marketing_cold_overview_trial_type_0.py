from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingColdOverviewTrialType0")


@_attrs_define
class EmailMarketingColdOverviewTrialType0:
    """The running free 7-day Cold Outreach trial (P7-271), or null when the organisation has none (a cold plan always wins
    over a trial). Past a limit the action is refused with `refusal.campaigns.coldTrialLimit`; nothing is deleted when
    the trial ends.

        Attributes:
            ends_at (datetime.datetime):
            emails_daily (int): Emails a day across every mailbox.
            emails_total (int): Emails across the whole trial.
            mailboxes (int): Mailboxes that may be connected.
            lead_credits (int): Lead credits the trial may spend.
            leads (int): Leads the organisation may hold.
    """

    ends_at: datetime.datetime
    emails_daily: int
    emails_total: int
    mailboxes: int
    lead_credits: int
    leads: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ends_at = self.ends_at.isoformat()

        emails_daily = self.emails_daily

        emails_total = self.emails_total

        mailboxes = self.mailboxes

        lead_credits = self.lead_credits

        leads = self.leads

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ends_at": ends_at,
                "emails_daily": emails_daily,
                "emails_total": emails_total,
                "mailboxes": mailboxes,
                "lead_credits": lead_credits,
                "leads": leads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        emails_daily = d.pop("emails_daily")

        emails_total = d.pop("emails_total")

        mailboxes = d.pop("mailboxes")

        lead_credits = d.pop("lead_credits")

        leads = d.pop("leads")

        email_marketing_cold_overview_trial_type_0 = cls(
            ends_at=ends_at,
            emails_daily=emails_daily,
            emails_total=emails_total,
            mailboxes=mailboxes,
            lead_credits=lead_credits,
            leads=leads,
        )

        email_marketing_cold_overview_trial_type_0.additional_properties = d
        return email_marketing_cold_overview_trial_type_0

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
