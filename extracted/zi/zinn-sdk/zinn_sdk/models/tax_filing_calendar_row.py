from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_filing_calendar_row_return_type import TaxFilingCalendarRowReturnType
from ..models.tax_filing_calendar_row_status import TaxFilingCalendarRowStatus

if TYPE_CHECKING:
    from ..models.tax_filing_calendar_row_reminders_sent_item import TaxFilingCalendarRowRemindersSentItem
    from ..models.tax_filing_reminder_slot import TaxFilingReminderSlot
    from ..models.tax_return_filing import TaxReturnFiling


T = TypeVar("T", bound="TaxFilingCalendarRow")


@_attrs_define
class TaxFilingCalendarRow:
    """
    Attributes:
        return_type (TaxFilingCalendarRowReturnType):
        registration (str):
        filed_in (str): Where the owner files it (Xero
        period_start (datetime.date):
        period_end (datetime.date):
        due_date (datetime.date):
        status (TaxFilingCalendarRowStatus):
        filing (None | TaxReturnFiling):
        next_reminder (None | TaxFilingReminderSlot):
        reminders (list[TaxFilingReminderSlot]):
        reminders_sent (list[TaxFilingCalendarRowRemindersSentItem]):
    """

    return_type: TaxFilingCalendarRowReturnType
    registration: str
    filed_in: str
    period_start: datetime.date
    period_end: datetime.date
    due_date: datetime.date
    status: TaxFilingCalendarRowStatus
    filing: None | TaxReturnFiling
    next_reminder: None | TaxFilingReminderSlot
    reminders: list[TaxFilingReminderSlot]
    reminders_sent: list[TaxFilingCalendarRowRemindersSentItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.tax_filing_reminder_slot import TaxFilingReminderSlot  # noqa: PLC0415
        from ..models.tax_return_filing import TaxReturnFiling  # noqa: PLC0415

        return_type = self.return_type.value

        registration = self.registration

        filed_in = self.filed_in

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        due_date = self.due_date.isoformat()

        status = self.status.value

        filing: dict[str, Any] | None
        if isinstance(self.filing, TaxReturnFiling):
            filing = self.filing.to_dict()
        else:
            filing = self.filing

        next_reminder: dict[str, Any] | None
        if isinstance(self.next_reminder, TaxFilingReminderSlot):
            next_reminder = self.next_reminder.to_dict()
        else:
            next_reminder = self.next_reminder

        reminders = []
        for reminders_item_data in self.reminders:
            reminders_item = reminders_item_data.to_dict()
            reminders.append(reminders_item)

        reminders_sent = []
        for reminders_sent_item_data in self.reminders_sent:
            reminders_sent_item = reminders_sent_item_data.to_dict()
            reminders_sent.append(reminders_sent_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "return_type": return_type,
                "registration": registration,
                "filed_in": filed_in,
                "period_start": period_start,
                "period_end": period_end,
                "due_date": due_date,
                "status": status,
                "filing": filing,
                "next_reminder": next_reminder,
                "reminders": reminders,
                "reminders_sent": reminders_sent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_filing_calendar_row_reminders_sent_item import TaxFilingCalendarRowRemindersSentItem  # noqa: PLC0415
        from ..models.tax_filing_reminder_slot import TaxFilingReminderSlot  # noqa: PLC0415
        from ..models.tax_return_filing import TaxReturnFiling  # noqa: PLC0415

        d = dict(src_dict)
        return_type = TaxFilingCalendarRowReturnType(d.pop("return_type"))

        registration = d.pop("registration")

        filed_in = d.pop("filed_in")

        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        due_date = datetime.date.fromisoformat(d.pop("due_date"))

        status = TaxFilingCalendarRowStatus(d.pop("status"))

        def _parse_filing(data: object) -> None | TaxReturnFiling:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                filing_type_0 = TaxReturnFiling.from_dict(data)

                return filing_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TaxReturnFiling, data)

        filing = _parse_filing(d.pop("filing"))

        def _parse_next_reminder(data: object) -> None | TaxFilingReminderSlot:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                next_reminder_type_0 = TaxFilingReminderSlot.from_dict(data)

                return next_reminder_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TaxFilingReminderSlot, data)

        next_reminder = _parse_next_reminder(d.pop("next_reminder"))

        reminders = []
        _reminders = d.pop("reminders")
        for reminders_item_data in _reminders:
            reminders_item = TaxFilingReminderSlot.from_dict(reminders_item_data)

            reminders.append(reminders_item)

        reminders_sent = []
        _reminders_sent = d.pop("reminders_sent")
        for reminders_sent_item_data in _reminders_sent:
            reminders_sent_item = TaxFilingCalendarRowRemindersSentItem.from_dict(reminders_sent_item_data)

            reminders_sent.append(reminders_sent_item)

        tax_filing_calendar_row = cls(
            return_type=return_type,
            registration=registration,
            filed_in=filed_in,
            period_start=period_start,
            period_end=period_end,
            due_date=due_date,
            status=status,
            filing=filing,
            next_reminder=next_reminder,
            reminders=reminders,
            reminders_sent=reminders_sent,
        )

        tax_filing_calendar_row.additional_properties = d
        return tax_filing_calendar_row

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
