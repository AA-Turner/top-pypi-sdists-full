from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.sms_marketing_campaign_report_status import SmsMarketingCampaignReportStatus

T = TypeVar("T", bound="SmsMarketingCampaignReport")


@_attrs_define
class SmsMarketingCampaignReport:
    """
    Attributes:
        campaign_id (UUID):
        status (SmsMarketingCampaignReportStatus):
        recipients (int):
        queued (int):
        sent (int):
        skipped (int): Opted out, no SMS consent, no number or a country not open since the list was snapshotted.
        failed (int):
        opted_out (int): Recipients who replied STOP after this campaign started.
        parts (int):
        spent_usd_micros (int):
        delivered (int): Sent messages the carrier confirmed delivered (Telnyx delivery receipt).
        undelivered (int): Sent messages the carrier or handset refused. The vendor charged for the attempt, so they are
            not refunded.
        unconfirmed (int): Sent messages the carrier gave no final answer for. `sent` minus these three is still
            awaiting a receipt.
    """

    campaign_id: UUID
    status: SmsMarketingCampaignReportStatus
    recipients: int
    queued: int
    sent: int
    skipped: int
    failed: int
    opted_out: int
    parts: int
    spent_usd_micros: int
    delivered: int
    undelivered: int
    unconfirmed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = str(self.campaign_id)

        status = self.status.value

        recipients = self.recipients

        queued = self.queued

        sent = self.sent

        skipped = self.skipped

        failed = self.failed

        opted_out = self.opted_out

        parts = self.parts

        spent_usd_micros = self.spent_usd_micros

        delivered = self.delivered

        undelivered = self.undelivered

        unconfirmed = self.unconfirmed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "status": status,
                "recipients": recipients,
                "queued": queued,
                "sent": sent,
                "skipped": skipped,
                "failed": failed,
                "opted_out": opted_out,
                "parts": parts,
                "spent_usd_micros": spent_usd_micros,
                "delivered": delivered,
                "undelivered": undelivered,
                "unconfirmed": unconfirmed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = UUID(d.pop("campaign_id"))

        status = SmsMarketingCampaignReportStatus(d.pop("status"))

        recipients = d.pop("recipients")

        queued = d.pop("queued")

        sent = d.pop("sent")

        skipped = d.pop("skipped")

        failed = d.pop("failed")

        opted_out = d.pop("opted_out")

        parts = d.pop("parts")

        spent_usd_micros = d.pop("spent_usd_micros")

        delivered = d.pop("delivered")

        undelivered = d.pop("undelivered")

        unconfirmed = d.pop("unconfirmed")

        sms_marketing_campaign_report = cls(
            campaign_id=campaign_id,
            status=status,
            recipients=recipients,
            queued=queued,
            sent=sent,
            skipped=skipped,
            failed=failed,
            opted_out=opted_out,
            parts=parts,
            spent_usd_micros=spent_usd_micros,
            delivered=delivered,
            undelivered=undelivered,
            unconfirmed=unconfirmed,
        )

        sms_marketing_campaign_report.additional_properties = d
        return sms_marketing_campaign_report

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
