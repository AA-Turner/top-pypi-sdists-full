from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dac_7_filing_state import Dac7FilingState
from ..types import UNSET, Unset

T = TypeVar("T", bound="Dac7Filing")


@_attrs_define
class Dac7Filing:
    """
    Attributes:
        reporting_year (int):
        state (Dac7FilingState): ⛔ Two states and never a third. There is deliberately no "snoozed": the reminder stops
            because the obligation was met, not because it was dismissed.
        due_on (datetime.date): 23:59 on 31 January following the reporting year.
        filed_at (datetime.datetime | None | Unset):
        filed_by (str | Unset):
        hmrc_reference (str | Unset):
        sellers_filed (int | None | Unset): How many sellers were in the file as submitted. A record, not a cache.
        reminders_sent (int | Unset):
        last_reminded_at (datetime.datetime | None | Unset):
        last_reminder_channels (list[str] | Unset): Which channels actually took the last reminder. ⛔ An EMPTY list
            beside a fresh `last_reminded_at` is the honest record of a reminder that ran and reached nobody — the state
            that otherwise looks identical to a healthy one.
        last_reminder_errors (list[str] | Unset):
        note (str | Unset):
    """

    reporting_year: int
    state: Dac7FilingState
    due_on: datetime.date
    filed_at: datetime.datetime | None | Unset = UNSET
    filed_by: str | Unset = UNSET
    hmrc_reference: str | Unset = UNSET
    sellers_filed: int | None | Unset = UNSET
    reminders_sent: int | Unset = UNSET
    last_reminded_at: datetime.datetime | None | Unset = UNSET
    last_reminder_channels: list[str] | Unset = UNSET
    last_reminder_errors: list[str] | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reporting_year = self.reporting_year

        state = self.state.value

        due_on = self.due_on.isoformat()

        filed_at: None | str | Unset
        if isinstance(self.filed_at, Unset):
            filed_at = UNSET
        elif isinstance(self.filed_at, datetime.datetime):
            filed_at = self.filed_at.isoformat()
        else:
            filed_at = self.filed_at

        filed_by = self.filed_by

        hmrc_reference = self.hmrc_reference

        sellers_filed: int | None | Unset
        if isinstance(self.sellers_filed, Unset):
            sellers_filed = UNSET
        else:
            sellers_filed = self.sellers_filed

        reminders_sent = self.reminders_sent

        last_reminded_at: None | str | Unset
        if isinstance(self.last_reminded_at, Unset):
            last_reminded_at = UNSET
        elif isinstance(self.last_reminded_at, datetime.datetime):
            last_reminded_at = self.last_reminded_at.isoformat()
        else:
            last_reminded_at = self.last_reminded_at

        last_reminder_channels: list[str] | Unset = UNSET
        if not isinstance(self.last_reminder_channels, Unset):
            last_reminder_channels = self.last_reminder_channels

        last_reminder_errors: list[str] | Unset = UNSET
        if not isinstance(self.last_reminder_errors, Unset):
            last_reminder_errors = self.last_reminder_errors

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reporting_year": reporting_year,
                "state": state,
                "due_on": due_on,
            }
        )
        if filed_at is not UNSET:
            field_dict["filed_at"] = filed_at
        if filed_by is not UNSET:
            field_dict["filed_by"] = filed_by
        if hmrc_reference is not UNSET:
            field_dict["hmrc_reference"] = hmrc_reference
        if sellers_filed is not UNSET:
            field_dict["sellers_filed"] = sellers_filed
        if reminders_sent is not UNSET:
            field_dict["reminders_sent"] = reminders_sent
        if last_reminded_at is not UNSET:
            field_dict["last_reminded_at"] = last_reminded_at
        if last_reminder_channels is not UNSET:
            field_dict["last_reminder_channels"] = last_reminder_channels
        if last_reminder_errors is not UNSET:
            field_dict["last_reminder_errors"] = last_reminder_errors
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reporting_year = d.pop("reporting_year")

        state = Dac7FilingState(d.pop("state"))

        due_on = datetime.date.fromisoformat(d.pop("due_on"))

        def _parse_filed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                filed_at_type_0 = datetime.datetime.fromisoformat(data)

                return filed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        filed_at = _parse_filed_at(d.pop("filed_at", UNSET))

        filed_by = d.pop("filed_by", UNSET)

        hmrc_reference = d.pop("hmrc_reference", UNSET)

        def _parse_sellers_filed(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sellers_filed = _parse_sellers_filed(d.pop("sellers_filed", UNSET))

        reminders_sent = d.pop("reminders_sent", UNSET)

        def _parse_last_reminded_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_reminded_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_reminded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_reminded_at = _parse_last_reminded_at(d.pop("last_reminded_at", UNSET))

        last_reminder_channels = cast(list[str], d.pop("last_reminder_channels", UNSET))

        last_reminder_errors = cast(list[str], d.pop("last_reminder_errors", UNSET))

        note = d.pop("note", UNSET)

        dac_7_filing = cls(
            reporting_year=reporting_year,
            state=state,
            due_on=due_on,
            filed_at=filed_at,
            filed_by=filed_by,
            hmrc_reference=hmrc_reference,
            sellers_filed=sellers_filed,
            reminders_sent=reminders_sent,
            last_reminded_at=last_reminded_at,
            last_reminder_channels=last_reminder_channels,
            last_reminder_errors=last_reminder_errors,
            note=note,
        )

        dac_7_filing.additional_properties = d
        return dac_7_filing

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
