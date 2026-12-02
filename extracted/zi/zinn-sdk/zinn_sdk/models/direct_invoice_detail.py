from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.direct_invoice_status import DirectInvoiceStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.direct_invoice_line import DirectInvoiceLine


T = TypeVar("T", bound="DirectInvoiceDetail")


@_attrs_define
class DirectInvoiceDetail:
    """
    Attributes:
        id (UUID):
        reference (str): The staff-facing reference (`ZD-B-2026-00017`). ⛔ NOT a VAT invoice number: that sequence must
            be gapless for a filing, and a document nobody pays would put a hole in it.
        recipient_email (str):
        recipient_country (str): ISO-3166-1 alpha-2. Decides the place of supply, the rate, the treatment and the return
            this money lands on.
        currency (str):
        status (DirectInvoiceStatus):
        subtotal_minor (int): NET, in integer minor units of `currency`. Frozen at issue.
        tax_minor (int):
        total_minor (int):
        created_at (datetime.datetime):
        lines (list[DirectInvoiceLine]):
        pay_url (str): The public payment link. ⛔ Returned on a single read only, never in a list: a list is the thing
            that gets logged and pasted into a ticket, and this is a live payment capability.
        recipient_name (str | Unset):
        recipient_company (str | Unset):
        recipient_tax_id (str | Unset): Place-of-supply evidence. It never wins a reverse charge on this path, because
            nothing here validates it and the seller carries the liability for one granted on a number that turns out to be
            invalid.
        locale (str | Unset): What the recipient reads the document in. Stored, not taken from whoever opens the link:
            an invoice to a French company is a French document however it is opened.
        due_on (datetime.date | None | Unset):
        notes (str | Unset): Free text the RECIPIENT reads — terms, a purchase-order number, what it was for.
        internal_note (str | Unset): Staff-only, and never serialized to the payer. What we wrote about them, beside
            what we wrote for them.
        sent_at (datetime.datetime | None | Unset):
        paid_at (datetime.datetime | None | Unset):
        reminders_sent (int | Unset):
        next_reminder_on (datetime.date | None | Unset): The chase cursor. `null` means "never chase again", not "chase
            immediately" — the sweep filters it out, which is what makes a finished ladder finished.
        payer_org_id (None | Unset | UUID): The lightweight tenant the payer got. `null` until they actually pay: a
            recipient who never pays leaves no tenant behind.
        order_id (None | Unset | UUID):
        invoice_id (None | Unset | UUID): The numbered VAT document, issued when the money landed. `null` on a paid
            invoice means the issuing sweep has not run yet — see the schema description.
        created_by (str | Unset):
        created_reason (str | Unset):
        void_reason (str | Unset):
    """

    id: UUID
    reference: str
    recipient_email: str
    recipient_country: str
    currency: str
    status: DirectInvoiceStatus
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    created_at: datetime.datetime
    lines: list[DirectInvoiceLine]
    pay_url: str
    recipient_name: str | Unset = UNSET
    recipient_company: str | Unset = UNSET
    recipient_tax_id: str | Unset = UNSET
    locale: str | Unset = UNSET
    due_on: datetime.date | None | Unset = UNSET
    notes: str | Unset = UNSET
    internal_note: str | Unset = UNSET
    sent_at: datetime.datetime | None | Unset = UNSET
    paid_at: datetime.datetime | None | Unset = UNSET
    reminders_sent: int | Unset = UNSET
    next_reminder_on: datetime.date | None | Unset = UNSET
    payer_org_id: None | Unset | UUID = UNSET
    order_id: None | Unset | UUID = UNSET
    invoice_id: None | Unset | UUID = UNSET
    created_by: str | Unset = UNSET
    created_reason: str | Unset = UNSET
    void_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        reference = self.reference

        recipient_email = self.recipient_email

        recipient_country = self.recipient_country

        currency = self.currency

        status = self.status.value

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        created_at = self.created_at.isoformat()

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        pay_url = self.pay_url

        recipient_name = self.recipient_name

        recipient_company = self.recipient_company

        recipient_tax_id = self.recipient_tax_id

        locale = self.locale

        due_on: None | str | Unset
        if isinstance(self.due_on, Unset):
            due_on = UNSET
        elif isinstance(self.due_on, datetime.date):
            due_on = self.due_on.isoformat()
        else:
            due_on = self.due_on

        notes = self.notes

        internal_note = self.internal_note

        sent_at: None | str | Unset
        if isinstance(self.sent_at, Unset):
            sent_at = UNSET
        elif isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        paid_at: None | str | Unset
        if isinstance(self.paid_at, Unset):
            paid_at = UNSET
        elif isinstance(self.paid_at, datetime.datetime):
            paid_at = self.paid_at.isoformat()
        else:
            paid_at = self.paid_at

        reminders_sent = self.reminders_sent

        next_reminder_on: None | str | Unset
        if isinstance(self.next_reminder_on, Unset):
            next_reminder_on = UNSET
        elif isinstance(self.next_reminder_on, datetime.date):
            next_reminder_on = self.next_reminder_on.isoformat()
        else:
            next_reminder_on = self.next_reminder_on

        payer_org_id: None | str | Unset
        if isinstance(self.payer_org_id, Unset):
            payer_org_id = UNSET
        elif isinstance(self.payer_org_id, UUID):
            payer_org_id = str(self.payer_org_id)
        else:
            payer_org_id = self.payer_org_id

        order_id: None | str | Unset
        if isinstance(self.order_id, Unset):
            order_id = UNSET
        elif isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        invoice_id: None | str | Unset
        if isinstance(self.invoice_id, Unset):
            invoice_id = UNSET
        elif isinstance(self.invoice_id, UUID):
            invoice_id = str(self.invoice_id)
        else:
            invoice_id = self.invoice_id

        created_by = self.created_by

        created_reason = self.created_reason

        void_reason = self.void_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "recipient_email": recipient_email,
                "recipient_country": recipient_country,
                "currency": currency,
                "status": status,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "created_at": created_at,
                "lines": lines,
                "pay_url": pay_url,
            }
        )
        if recipient_name is not UNSET:
            field_dict["recipient_name"] = recipient_name
        if recipient_company is not UNSET:
            field_dict["recipient_company"] = recipient_company
        if recipient_tax_id is not UNSET:
            field_dict["recipient_tax_id"] = recipient_tax_id
        if locale is not UNSET:
            field_dict["locale"] = locale
        if due_on is not UNSET:
            field_dict["due_on"] = due_on
        if notes is not UNSET:
            field_dict["notes"] = notes
        if internal_note is not UNSET:
            field_dict["internal_note"] = internal_note
        if sent_at is not UNSET:
            field_dict["sent_at"] = sent_at
        if paid_at is not UNSET:
            field_dict["paid_at"] = paid_at
        if reminders_sent is not UNSET:
            field_dict["reminders_sent"] = reminders_sent
        if next_reminder_on is not UNSET:
            field_dict["next_reminder_on"] = next_reminder_on
        if payer_org_id is not UNSET:
            field_dict["payer_org_id"] = payer_org_id
        if order_id is not UNSET:
            field_dict["order_id"] = order_id
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if created_reason is not UNSET:
            field_dict["created_reason"] = created_reason
        if void_reason is not UNSET:
            field_dict["void_reason"] = void_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.direct_invoice_line import DirectInvoiceLine  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        recipient_email = d.pop("recipient_email")

        recipient_country = d.pop("recipient_country")

        currency = d.pop("currency")

        status = DirectInvoiceStatus(d.pop("status"))

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = DirectInvoiceLine.from_dict(lines_item_data)

            lines.append(lines_item)

        pay_url = d.pop("pay_url")

        recipient_name = d.pop("recipient_name", UNSET)

        recipient_company = d.pop("recipient_company", UNSET)

        recipient_tax_id = d.pop("recipient_tax_id", UNSET)

        locale = d.pop("locale", UNSET)

        def _parse_due_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_on_type_0 = datetime.date.fromisoformat(data)

                return due_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        due_on = _parse_due_on(d.pop("due_on", UNSET))

        notes = d.pop("notes", UNSET)

        internal_note = d.pop("internal_note", UNSET)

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

        reminders_sent = d.pop("reminders_sent", UNSET)

        def _parse_next_reminder_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_reminder_on_type_0 = datetime.date.fromisoformat(data)

                return next_reminder_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        next_reminder_on = _parse_next_reminder_on(d.pop("next_reminder_on", UNSET))

        def _parse_payer_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                payer_org_id_type_0 = UUID(data)

                return payer_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        payer_org_id = _parse_payer_org_id(d.pop("payer_org_id", UNSET))

        def _parse_order_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_id_type_0 = UUID(data)

                return order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        order_id = _parse_order_id(d.pop("order_id", UNSET))

        def _parse_invoice_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invoice_id_type_0 = UUID(data)

                return invoice_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        invoice_id = _parse_invoice_id(d.pop("invoice_id", UNSET))

        created_by = d.pop("created_by", UNSET)

        created_reason = d.pop("created_reason", UNSET)

        void_reason = d.pop("void_reason", UNSET)

        direct_invoice_detail = cls(
            id=id,
            reference=reference,
            recipient_email=recipient_email,
            recipient_country=recipient_country,
            currency=currency,
            status=status,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            created_at=created_at,
            lines=lines,
            pay_url=pay_url,
            recipient_name=recipient_name,
            recipient_company=recipient_company,
            recipient_tax_id=recipient_tax_id,
            locale=locale,
            due_on=due_on,
            notes=notes,
            internal_note=internal_note,
            sent_at=sent_at,
            paid_at=paid_at,
            reminders_sent=reminders_sent,
            next_reminder_on=next_reminder_on,
            payer_org_id=payer_org_id,
            order_id=order_id,
            invoice_id=invoice_id,
            created_by=created_by,
            created_reason=created_reason,
            void_reason=void_reason,
        )

        direct_invoice_detail.additional_properties = d
        return direct_invoice_detail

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
