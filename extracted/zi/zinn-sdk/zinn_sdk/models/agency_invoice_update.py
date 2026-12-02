from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite


T = TypeVar("T", bound="AgencyInvoiceUpdate")


@_attrs_define
class AgencyInvoiceUpdate:
    """⛔ Draft only. An issued invoice's figures are frozen and this answers `409`.

    Attributes:
        currency (str | Unset):
        issue_date (datetime.date | Unset):
        due_date (datetime.date | None | Unset):
        reference (str | Unset):
        notes (str | Unset):
        footer (str | Unset):
        lines (list[AgencyInvoiceLineWrite] | Unset):
    """

    currency: str | Unset = UNSET
    issue_date: datetime.date | Unset = UNSET
    due_date: datetime.date | None | Unset = UNSET
    reference: str | Unset = UNSET
    notes: str | Unset = UNSET
    footer: str | Unset = UNSET
    lines: list[AgencyInvoiceLineWrite] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        issue_date: str | Unset = UNSET
        if not isinstance(self.issue_date, Unset):
            issue_date = self.issue_date.isoformat()

        due_date: None | str | Unset
        if isinstance(self.due_date, Unset):
            due_date = UNSET
        elif isinstance(self.due_date, datetime.date):
            due_date = self.due_date.isoformat()
        else:
            due_date = self.due_date

        reference = self.reference

        notes = self.notes

        footer = self.footer

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if currency is not UNSET:
            field_dict["currency"] = currency
        if issue_date is not UNSET:
            field_dict["issue_date"] = issue_date
        if due_date is not UNSET:
            field_dict["due_date"] = due_date
        if reference is not UNSET:
            field_dict["reference"] = reference
        if notes is not UNSET:
            field_dict["notes"] = notes
        if footer is not UNSET:
            field_dict["footer"] = footer
        if lines is not UNSET:
            field_dict["lines"] = lines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency", UNSET)

        _issue_date = d.pop("issue_date", UNSET)
        issue_date: datetime.date | Unset
        if isinstance(_issue_date, Unset):
            issue_date = UNSET
        else:
            issue_date = datetime.date.fromisoformat(_issue_date)

        def _parse_due_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_date_type_0 = datetime.date.fromisoformat(data)

                return due_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        due_date = _parse_due_date(d.pop("due_date", UNSET))

        reference = d.pop("reference", UNSET)

        notes = d.pop("notes", UNSET)

        footer = d.pop("footer", UNSET)

        _lines = d.pop("lines", UNSET)
        lines: list[AgencyInvoiceLineWrite] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = AgencyInvoiceLineWrite.from_dict(lines_item_data)

                lines.append(lines_item)

        agency_invoice_update = cls(
            currency=currency,
            issue_date=issue_date,
            due_date=due_date,
            reference=reference,
            notes=notes,
            footer=footer,
            lines=lines,
        )

        return agency_invoice_update
