from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.agency_recurring_write_cadence import AgencyRecurringWriteCadence
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite


T = TypeVar("T", bound="AgencyRecurringWrite")


@_attrs_define
class AgencyRecurringWrite:
    """
    Attributes:
        client_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str | Unset):
        cadence (AgencyRecurringWriteCadence | Unset):
        currency (str | Unset):
        lines (list[AgencyInvoiceLineWrite] | Unset):
        notes (str | Unset):
        reference (str | Unset):
        next_issue_on (datetime.date | Unset):
        ends_on (datetime.date | None | Unset):
        auto_send (bool | Unset):
    """

    client_id: UUID | Unset = UNSET
    name: str | Unset = UNSET
    cadence: AgencyRecurringWriteCadence | Unset = UNSET
    currency: str | Unset = UNSET
    lines: list[AgencyInvoiceLineWrite] | Unset = UNSET
    notes: str | Unset = UNSET
    reference: str | Unset = UNSET
    next_issue_on: datetime.date | Unset = UNSET
    ends_on: datetime.date | None | Unset = UNSET
    auto_send: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        client_id: str | Unset = UNSET
        if not isinstance(self.client_id, Unset):
            client_id = str(self.client_id)

        name = self.name

        cadence: str | Unset = UNSET
        if not isinstance(self.cadence, Unset):
            cadence = self.cadence.value

        currency = self.currency

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        notes = self.notes

        reference = self.reference

        next_issue_on: str | Unset = UNSET
        if not isinstance(self.next_issue_on, Unset):
            next_issue_on = self.next_issue_on.isoformat()

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        auto_send = self.auto_send

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if name is not UNSET:
            field_dict["name"] = name
        if cadence is not UNSET:
            field_dict["cadence"] = cadence
        if currency is not UNSET:
            field_dict["currency"] = currency
        if lines is not UNSET:
            field_dict["lines"] = lines
        if notes is not UNSET:
            field_dict["notes"] = notes
        if reference is not UNSET:
            field_dict["reference"] = reference
        if next_issue_on is not UNSET:
            field_dict["next_issue_on"] = next_issue_on
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on
        if auto_send is not UNSET:
            field_dict["auto_send"] = auto_send

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite  # noqa: PLC0415

        d = dict(src_dict)
        _client_id = d.pop("client_id", UNSET)
        client_id: UUID | Unset
        if isinstance(_client_id, Unset):
            client_id = UNSET
        else:
            client_id = UUID(_client_id)

        name = d.pop("name", UNSET)

        _cadence = d.pop("cadence", UNSET)
        cadence: AgencyRecurringWriteCadence | Unset
        if isinstance(_cadence, Unset):
            cadence = UNSET
        else:
            cadence = AgencyRecurringWriteCadence(_cadence)

        currency = d.pop("currency", UNSET)

        _lines = d.pop("lines", UNSET)
        lines: list[AgencyInvoiceLineWrite] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = AgencyInvoiceLineWrite.from_dict(lines_item_data)

                lines.append(lines_item)

        notes = d.pop("notes", UNSET)

        reference = d.pop("reference", UNSET)

        _next_issue_on = d.pop("next_issue_on", UNSET)
        next_issue_on: datetime.date | Unset
        if isinstance(_next_issue_on, Unset):
            next_issue_on = UNSET
        else:
            next_issue_on = datetime.date.fromisoformat(_next_issue_on)

        def _parse_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        ends_on = _parse_ends_on(d.pop("ends_on", UNSET))

        auto_send = d.pop("auto_send", UNSET)

        agency_recurring_write = cls(
            client_id=client_id,
            name=name,
            cadence=cadence,
            currency=currency,
            lines=lines,
            notes=notes,
            reference=reference,
            next_issue_on=next_issue_on,
            ends_on=ends_on,
            auto_send=auto_send,
        )

        return agency_recurring_write
