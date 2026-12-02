from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_client_write import AgencyClientWrite
    from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite


T = TypeVar("T", bound="AgencyInvoiceCreate")


@_attrs_define
class AgencyInvoiceCreate:
    """⚖️ Both doors the owner asked for: name a saved `client_id`, or send a `client` object to create one inline — a
    client typed during invoicing is SAVED, so next time it can simply be selected.

        Attributes:
            client_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            client (AgencyClientWrite | Unset):
            currency (str | Unset):
            issue_date (datetime.date | Unset):
            due_date (datetime.date | Unset):
            reference (str | Unset):
            notes (str | Unset):
            footer (str | Unset):
            lines (list[AgencyInvoiceLineWrite] | Unset):
    """

    client_id: UUID | Unset = UNSET
    client: AgencyClientWrite | Unset = UNSET
    currency: str | Unset = UNSET
    issue_date: datetime.date | Unset = UNSET
    due_date: datetime.date | Unset = UNSET
    reference: str | Unset = UNSET
    notes: str | Unset = UNSET
    footer: str | Unset = UNSET
    lines: list[AgencyInvoiceLineWrite] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        client_id: str | Unset = UNSET
        if not isinstance(self.client_id, Unset):
            client_id = str(self.client_id)

        client: dict[str, Any] | Unset = UNSET
        if not isinstance(self.client, Unset):
            client = self.client.to_dict()

        currency = self.currency

        issue_date: str | Unset = UNSET
        if not isinstance(self.issue_date, Unset):
            issue_date = self.issue_date.isoformat()

        due_date: str | Unset = UNSET
        if not isinstance(self.due_date, Unset):
            due_date = self.due_date.isoformat()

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
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if client is not UNSET:
            field_dict["client"] = client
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
        from ..models.agency_client_write import AgencyClientWrite  # noqa: PLC0415
        from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite  # noqa: PLC0415

        d = dict(src_dict)
        _client_id = d.pop("client_id", UNSET)
        client_id: UUID | Unset
        if isinstance(_client_id, Unset):
            client_id = UNSET
        else:
            client_id = UUID(_client_id)

        _client = d.pop("client", UNSET)
        client: AgencyClientWrite | Unset
        if isinstance(_client, Unset):
            client = UNSET
        else:
            client = AgencyClientWrite.from_dict(_client)

        currency = d.pop("currency", UNSET)

        _issue_date = d.pop("issue_date", UNSET)
        issue_date: datetime.date | Unset
        if isinstance(_issue_date, Unset):
            issue_date = UNSET
        else:
            issue_date = datetime.date.fromisoformat(_issue_date)

        _due_date = d.pop("due_date", UNSET)
        due_date: datetime.date | Unset
        if isinstance(_due_date, Unset):
            due_date = UNSET
        else:
            due_date = datetime.date.fromisoformat(_due_date)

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

        agency_invoice_create = cls(
            client_id=client_id,
            client=client,
            currency=currency,
            issue_date=issue_date,
            due_date=due_date,
            reference=reference,
            notes=notes,
            footer=footer,
            lines=lines,
        )

        return agency_invoice_create
