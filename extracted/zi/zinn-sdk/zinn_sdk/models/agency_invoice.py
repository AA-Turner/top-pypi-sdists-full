from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_invoice_status import AgencyInvoiceStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoice_line import AgencyInvoiceLine
    from ..models.agency_invoice_payment import AgencyInvoicePayment
    from ..models.agency_invoice_tax_group import AgencyInvoiceTaxGroup


T = TypeVar("T", bound="AgencyInvoice")


@_attrs_define
class AgencyInvoice:
    """One invoice an agency has raised against its own client. ⛔⛔ Not a Zinn® invoice: different company, different tax
    registration, different number series, and money that never touches our balance.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            status (AgencyInvoiceStatus):
            currency (str):
            issue_date (datetime.date):
            total_minor (int):
            number (str | Unset): The agency's own number. ⛔ Empty until issue: a number allocated to something that may
                never be sent leaves a hole in a sequence.
            is_overdue (bool | Unset): ⭐ DERIVED from the due date and the status, never stored — so there is no sweep to
                maintain a flag and nothing to go stale. A draft is never overdue however old it is: nobody has been asked to
                pay it.
            client_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            client_name (str | Unset):
            due_date (datetime.date | None | Unset):
            reference (str | Unset):
            notes (str | Unset):
            footer (str | Unset):
            subtotal_minor (int | Unset):
            discount_minor (int | Unset):
            tax_minor (int | Unset):
            amount_paid_minor (int | Unset):
            amount_due_minor (int | Unset):
            tax_breakdown (list[AgencyInvoiceTaxGroup] | Unset):
            source (str | Unset): Where the invoice came from — `time_tracking` when it was generated from tracked hours,
                empty when an agency typed it.
            sent_at (datetime.datetime | None | Unset):
            last_sent_to (str | Unset):
            paid_at (datetime.datetime | None | Unset):
            void_reason (str | Unset):
            created_at (datetime.datetime | Unset):
            lines (list[AgencyInvoiceLine] | Unset):
            payments (list[AgencyInvoicePayment] | Unset):
            portal_url (None | str | Unset): The payment link to send to the client. ⛔ Returned on a SINGLE-invoice read
                only, never in a list: a list is the thing that gets logged, cached and pasted into a support ticket, and every
                row of it would be a live payment capability. `null` while the invoice is a draft, void, or the link has been
                revoked.
    """

    id: UUID
    status: AgencyInvoiceStatus
    currency: str
    issue_date: datetime.date
    total_minor: int
    number: str | Unset = UNSET
    is_overdue: bool | Unset = UNSET
    client_id: UUID | Unset = UNSET
    client_name: str | Unset = UNSET
    due_date: datetime.date | None | Unset = UNSET
    reference: str | Unset = UNSET
    notes: str | Unset = UNSET
    footer: str | Unset = UNSET
    subtotal_minor: int | Unset = UNSET
    discount_minor: int | Unset = UNSET
    tax_minor: int | Unset = UNSET
    amount_paid_minor: int | Unset = UNSET
    amount_due_minor: int | Unset = UNSET
    tax_breakdown: list[AgencyInvoiceTaxGroup] | Unset = UNSET
    source: str | Unset = UNSET
    sent_at: datetime.datetime | None | Unset = UNSET
    last_sent_to: str | Unset = UNSET
    paid_at: datetime.datetime | None | Unset = UNSET
    void_reason: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    lines: list[AgencyInvoiceLine] | Unset = UNSET
    payments: list[AgencyInvoicePayment] | Unset = UNSET
    portal_url: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        currency = self.currency

        issue_date = self.issue_date.isoformat()

        total_minor = self.total_minor

        number = self.number

        is_overdue = self.is_overdue

        client_id: str | Unset = UNSET
        if not isinstance(self.client_id, Unset):
            client_id = str(self.client_id)

        client_name = self.client_name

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

        subtotal_minor = self.subtotal_minor

        discount_minor = self.discount_minor

        tax_minor = self.tax_minor

        amount_paid_minor = self.amount_paid_minor

        amount_due_minor = self.amount_due_minor

        tax_breakdown: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tax_breakdown, Unset):
            tax_breakdown = []
            for tax_breakdown_item_data in self.tax_breakdown:
                tax_breakdown_item = tax_breakdown_item_data.to_dict()
                tax_breakdown.append(tax_breakdown_item)

        source = self.source

        sent_at: None | str | Unset
        if isinstance(self.sent_at, Unset):
            sent_at = UNSET
        elif isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        last_sent_to = self.last_sent_to

        paid_at: None | str | Unset
        if isinstance(self.paid_at, Unset):
            paid_at = UNSET
        elif isinstance(self.paid_at, datetime.datetime):
            paid_at = self.paid_at.isoformat()
        else:
            paid_at = self.paid_at

        void_reason = self.void_reason

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        payments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.payments, Unset):
            payments = []
            for payments_item_data in self.payments:
                payments_item = payments_item_data.to_dict()
                payments.append(payments_item)

        portal_url: None | str | Unset
        if isinstance(self.portal_url, Unset):
            portal_url = UNSET
        else:
            portal_url = self.portal_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "currency": currency,
                "issue_date": issue_date,
                "total_minor": total_minor,
            }
        )
        if number is not UNSET:
            field_dict["number"] = number
        if is_overdue is not UNSET:
            field_dict["is_overdue"] = is_overdue
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if client_name is not UNSET:
            field_dict["client_name"] = client_name
        if due_date is not UNSET:
            field_dict["due_date"] = due_date
        if reference is not UNSET:
            field_dict["reference"] = reference
        if notes is not UNSET:
            field_dict["notes"] = notes
        if footer is not UNSET:
            field_dict["footer"] = footer
        if subtotal_minor is not UNSET:
            field_dict["subtotal_minor"] = subtotal_minor
        if discount_minor is not UNSET:
            field_dict["discount_minor"] = discount_minor
        if tax_minor is not UNSET:
            field_dict["tax_minor"] = tax_minor
        if amount_paid_minor is not UNSET:
            field_dict["amount_paid_minor"] = amount_paid_minor
        if amount_due_minor is not UNSET:
            field_dict["amount_due_minor"] = amount_due_minor
        if tax_breakdown is not UNSET:
            field_dict["tax_breakdown"] = tax_breakdown
        if source is not UNSET:
            field_dict["source"] = source
        if sent_at is not UNSET:
            field_dict["sent_at"] = sent_at
        if last_sent_to is not UNSET:
            field_dict["last_sent_to"] = last_sent_to
        if paid_at is not UNSET:
            field_dict["paid_at"] = paid_at
        if void_reason is not UNSET:
            field_dict["void_reason"] = void_reason
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if lines is not UNSET:
            field_dict["lines"] = lines
        if payments is not UNSET:
            field_dict["payments"] = payments
        if portal_url is not UNSET:
            field_dict["portal_url"] = portal_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_line import AgencyInvoiceLine  # noqa: PLC0415
        from ..models.agency_invoice_payment import AgencyInvoicePayment  # noqa: PLC0415
        from ..models.agency_invoice_tax_group import AgencyInvoiceTaxGroup  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = AgencyInvoiceStatus(d.pop("status"))

        currency = d.pop("currency")

        issue_date = datetime.date.fromisoformat(d.pop("issue_date"))

        total_minor = d.pop("total_minor")

        number = d.pop("number", UNSET)

        is_overdue = d.pop("is_overdue", UNSET)

        _client_id = d.pop("client_id", UNSET)
        client_id: UUID | Unset
        if isinstance(_client_id, Unset):
            client_id = UNSET
        else:
            client_id = UUID(_client_id)

        client_name = d.pop("client_name", UNSET)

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

        subtotal_minor = d.pop("subtotal_minor", UNSET)

        discount_minor = d.pop("discount_minor", UNSET)

        tax_minor = d.pop("tax_minor", UNSET)

        amount_paid_minor = d.pop("amount_paid_minor", UNSET)

        amount_due_minor = d.pop("amount_due_minor", UNSET)

        _tax_breakdown = d.pop("tax_breakdown", UNSET)
        tax_breakdown: list[AgencyInvoiceTaxGroup] | Unset = UNSET
        if _tax_breakdown is not UNSET:
            tax_breakdown = []
            for tax_breakdown_item_data in _tax_breakdown:
                tax_breakdown_item = AgencyInvoiceTaxGroup.from_dict(tax_breakdown_item_data)

                tax_breakdown.append(tax_breakdown_item)

        source = d.pop("source", UNSET)

        def _parse_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        sent_at = _parse_sent_at(d.pop("sent_at", UNSET))

        last_sent_to = d.pop("last_sent_to", UNSET)

        def _parse_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        paid_at = _parse_paid_at(d.pop("paid_at", UNSET))

        void_reason = d.pop("void_reason", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _lines = d.pop("lines", UNSET)
        lines: list[AgencyInvoiceLine] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = AgencyInvoiceLine.from_dict(lines_item_data)

                lines.append(lines_item)

        _payments = d.pop("payments", UNSET)
        payments: list[AgencyInvoicePayment] | Unset = UNSET
        if _payments is not UNSET:
            payments = []
            for payments_item_data in _payments:
                payments_item = AgencyInvoicePayment.from_dict(payments_item_data)

                payments.append(payments_item)

        def _parse_portal_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        portal_url = _parse_portal_url(d.pop("portal_url", UNSET))

        agency_invoice = cls(
            id=id,
            status=status,
            currency=currency,
            issue_date=issue_date,
            total_minor=total_minor,
            number=number,
            is_overdue=is_overdue,
            client_id=client_id,
            client_name=client_name,
            due_date=due_date,
            reference=reference,
            notes=notes,
            footer=footer,
            subtotal_minor=subtotal_minor,
            discount_minor=discount_minor,
            tax_minor=tax_minor,
            amount_paid_minor=amount_paid_minor,
            amount_due_minor=amount_due_minor,
            tax_breakdown=tax_breakdown,
            source=source,
            sent_at=sent_at,
            last_sent_to=last_sent_to,
            paid_at=paid_at,
            void_reason=void_reason,
            created_at=created_at,
            lines=lines,
            payments=payments,
            portal_url=portal_url,
        )

        agency_invoice.additional_properties = d
        return agency_invoice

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
