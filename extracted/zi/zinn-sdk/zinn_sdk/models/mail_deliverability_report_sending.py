from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.mailbox_send_meter import MailboxSendMeter


T = TypeVar("T", bound="MailDeliverabilityReportSending")


@_attrs_define
class MailDeliverabilityReportSending:
    """
    Attributes:
        hour_started_at (datetime.datetime):
        mailbox_hourly_limit (int):
        domain_hourly_limit (int):
        domain_sent_this_hour (int):
        mailboxes (list[MailboxSendMeter]):
    """

    hour_started_at: datetime.datetime
    mailbox_hourly_limit: int
    domain_hourly_limit: int
    domain_sent_this_hour: int
    mailboxes: list[MailboxSendMeter]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hour_started_at = self.hour_started_at.isoformat()

        mailbox_hourly_limit = self.mailbox_hourly_limit

        domain_hourly_limit = self.domain_hourly_limit

        domain_sent_this_hour = self.domain_sent_this_hour

        mailboxes = []
        for mailboxes_item_data in self.mailboxes:
            mailboxes_item = mailboxes_item_data.to_dict()
            mailboxes.append(mailboxes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hour_started_at": hour_started_at,
                "mailbox_hourly_limit": mailbox_hourly_limit,
                "domain_hourly_limit": domain_hourly_limit,
                "domain_sent_this_hour": domain_sent_this_hour,
                "mailboxes": mailboxes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mailbox_send_meter import MailboxSendMeter  # noqa: PLC0415

        d = dict(src_dict)
        hour_started_at = datetime.datetime.fromisoformat(d.pop("hour_started_at"))

        mailbox_hourly_limit = d.pop("mailbox_hourly_limit")

        domain_hourly_limit = d.pop("domain_hourly_limit")

        domain_sent_this_hour = d.pop("domain_sent_this_hour")

        mailboxes = []
        _mailboxes = d.pop("mailboxes")
        for mailboxes_item_data in _mailboxes:
            mailboxes_item = MailboxSendMeter.from_dict(mailboxes_item_data)

            mailboxes.append(mailboxes_item)

        mail_deliverability_report_sending = cls(
            hour_started_at=hour_started_at,
            mailbox_hourly_limit=mailbox_hourly_limit,
            domain_hourly_limit=domain_hourly_limit,
            domain_sent_this_hour=domain_sent_this_hour,
            mailboxes=mailboxes,
        )

        mail_deliverability_report_sending.additional_properties = d
        return mail_deliverability_report_sending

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
