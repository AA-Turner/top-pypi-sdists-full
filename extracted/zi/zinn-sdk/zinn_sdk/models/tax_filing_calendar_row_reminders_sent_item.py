from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_filing_calendar_row_reminders_sent_item_status import TaxFilingCalendarRowRemindersSentItemStatus

T = TypeVar("T", bound="TaxFilingCalendarRowRemindersSentItem")


@_attrs_define
class TaxFilingCalendarRowRemindersSentItem:
    """
    Attributes:
        kind (str):
        scheduled_on (datetime.date):
        status (TaxFilingCalendarRowRemindersSentItemStatus):
        delivered (list[str]):
        sent_at (datetime.datetime | None):
    """

    kind: str
    scheduled_on: datetime.date
    status: TaxFilingCalendarRowRemindersSentItemStatus
    delivered: list[str]
    sent_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        scheduled_on = self.scheduled_on.isoformat()

        status = self.status.value

        delivered = self.delivered

        sent_at: None | str
        if isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "scheduled_on": scheduled_on,
                "status": status,
                "delivered": delivered,
                "sent_at": sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        scheduled_on = datetime.date.fromisoformat(d.pop("scheduled_on"))

        status = TaxFilingCalendarRowRemindersSentItemStatus(d.pop("status"))

        delivered = cast(list[str], d.pop("delivered"))

        def _parse_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sent_at = _parse_sent_at(d.pop("sent_at"))

        tax_filing_calendar_row_reminders_sent_item = cls(
            kind=kind,
            scheduled_on=scheduled_on,
            status=status,
            delivered=delivered,
            sent_at=sent_at,
        )

        tax_filing_calendar_row_reminders_sent_item.additional_properties = d
        return tax_filing_calendar_row_reminders_sent_item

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
