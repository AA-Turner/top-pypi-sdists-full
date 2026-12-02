from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_deliverability_report_advice_item import MailDeliverabilityReportAdviceItem

if TYPE_CHECKING:
    from ..models.mail_deliverability_counts import MailDeliverabilityCounts
    from ..models.mail_deliverability_day import MailDeliverabilityDay
    from ..models.mail_deliverability_report_sending import MailDeliverabilityReportSending
    from ..models.mail_deliverability_report_sending_address import MailDeliverabilityReportSendingAddress


T = TypeVar("T", bound="MailDeliverabilityReport")


@_attrs_define
class MailDeliverabilityReport:
    """P4-076. One mail domain's DMARC results by day, the shared sending address's blocklist state and the per-mailbox
    sent-this-hour meter. See `getMailDeliverabilityReport`.

        Attributes:
            fqdn (str):
            window_days (int): Days of history in `days`.
            recent_days (int): Days summed in `recent`.
            days (list[MailDeliverabilityDay]): One entry per UTC day that has a report, oldest first. Empty until receivers
                report.
            recent (MailDeliverabilityCounts):
            sending_address (MailDeliverabilityReportSendingAddress):
            sending (MailDeliverabilityReportSending):
            advice (list[MailDeliverabilityReportAdviceItem]):
    """

    fqdn: str
    window_days: int
    recent_days: int
    days: list[MailDeliverabilityDay]
    recent: MailDeliverabilityCounts
    sending_address: MailDeliverabilityReportSendingAddress
    sending: MailDeliverabilityReportSending
    advice: list[MailDeliverabilityReportAdviceItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        window_days = self.window_days

        recent_days = self.recent_days

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        recent = self.recent.to_dict()

        sending_address = self.sending_address.to_dict()

        sending = self.sending.to_dict()

        advice = []
        for advice_item_data in self.advice:
            advice_item = advice_item_data.value
            advice.append(advice_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "window_days": window_days,
                "recent_days": recent_days,
                "days": days,
                "recent": recent,
                "sending_address": sending_address,
                "sending": sending,
                "advice": advice,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_deliverability_counts import MailDeliverabilityCounts  # noqa: PLC0415
        from ..models.mail_deliverability_day import MailDeliverabilityDay  # noqa: PLC0415
        from ..models.mail_deliverability_report_sending import MailDeliverabilityReportSending  # noqa: PLC0415
        from ..models.mail_deliverability_report_sending_address import MailDeliverabilityReportSendingAddress  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        window_days = d.pop("window_days")

        recent_days = d.pop("recent_days")

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = MailDeliverabilityDay.from_dict(days_item_data)

            days.append(days_item)

        recent = MailDeliverabilityCounts.from_dict(d.pop("recent"))

        sending_address = MailDeliverabilityReportSendingAddress.from_dict(d.pop("sending_address"))

        sending = MailDeliverabilityReportSending.from_dict(d.pop("sending"))

        advice = []
        _advice = d.pop("advice")
        for advice_item_data in _advice:
            advice_item = MailDeliverabilityReportAdviceItem(advice_item_data)

            advice.append(advice_item)

        mail_deliverability_report = cls(
            fqdn=fqdn,
            window_days=window_days,
            recent_days=recent_days,
            days=days,
            recent=recent,
            sending_address=sending_address,
            sending=sending,
            advice=advice,
        )

        mail_deliverability_report.additional_properties = d
        return mail_deliverability_report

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
