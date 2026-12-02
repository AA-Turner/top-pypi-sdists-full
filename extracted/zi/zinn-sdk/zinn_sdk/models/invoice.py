from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.invoice_document_type import InvoiceDocumentType
from ..models.invoice_status import InvoiceStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.invoice_line import InvoiceLine
    from ..models.invoice_vat_check import InvoiceVatCheck
    from ..models.payment import Payment


T = TypeVar("T", bound="Invoice")


@_attrs_define
class Invoice:
    """A legal billing document — an invoice or a credit note (docs/34 §1). An immutable snapshot with a gapless, per-
    entity number, a captured tax treatment and frozen FX rates; a reprint years later is byte-identical to the
    original. Amounts are integer minor units (§2.8); the margin/registrar-cost fields on the underlying order are never
    exposed (§2.4).

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            document_type (InvoiceDocumentType): Which kind of legal document this is (docs/34 §1.3). An `invoice` is what
                we bill; a `credit_note` is what we un-bill — it carries its own `ZD-CRN` series number and names the invoice it
                credits in `credits_invoice_id`.
            number (str): The gapless legal document number (docs/34 §1.2), allocated per legal entity, series and year.
                Credit notes use the separate `ZD-CRN` series. Example: ZD-INV-2026-000123.
            status (InvoiceStatus): A billing document's payment state, read off the document itself (docs/34 §4.1). `paid`
                — money captured; `due` — issued and still owed; `overdue` — past its due date unpaid; `refunded` — the money
                went back; `credited` — the whole of it has been un-billed by credit notes, and a credit note itself always
                reads `credited`.

                ⛔ `canceled` was removed in #710. It was reachable only while this endpoint projected `Order` rows: a canceled
                order is never invoiced, so no legal document can carry that state. `overdue` and `credited` are the two members
                that arrived with the real `Invoice` model. Of the five, `due`/`paid`/`credited` are produced today; `overdue`
                and `refunded` are declared because the column can hold them and this endpoint serves that column — dunning does
                not yet write either.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            subtotal_minor (int):
            tax_minor (int):
            discount_minor (int):
            total_minor (int):
            pdf_url (None | str): A short-lived PDF link once rendered (docs/34 §4.2); null until then.
            lines (list[InvoiceLine]):
            payments (list[Payment]): Payment attempts against the order this document bills, so a customer can see how an
                invoice was settled. Empty for a document with no order.
            created_at (datetime.datetime):
            order_id (None | Unset | UUID): The order this document bills; null for a document raised without one.
            credits_invoice_id (None | Unset | UUID): For a `credit_note`, the invoice it un-bills. Always null on an
                `invoice`.
            issued_at (datetime.datetime | None | Unset): When the document was issued and its number allocated.
            vat_check (InvoiceVatCheck | None | Unset): P1-159: the proof of the buyer's VAT-number check that a reverse
                charge rests on, frozen on the invoice when it was issued (which registry, what it answered, when, and its
                consultation number when it issued one). Null on a credit note, a consumer sale, or an invoice issued before the
                proof was kept.
    """

    id: UUID
    document_type: InvoiceDocumentType
    number: str
    status: InvoiceStatus
    currency: str
    subtotal_minor: int
    tax_minor: int
    discount_minor: int
    total_minor: int
    pdf_url: None | str
    lines: list[InvoiceLine]
    payments: list[Payment]
    created_at: datetime.datetime
    order_id: None | Unset | UUID = UNSET
    credits_invoice_id: None | Unset | UUID = UNSET
    issued_at: datetime.datetime | None | Unset = UNSET
    vat_check: InvoiceVatCheck | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.invoice_vat_check import InvoiceVatCheck  # noqa: PLC0415

        id = str(self.id)

        document_type = self.document_type.value

        number = self.number

        status = self.status.value

        currency = self.currency

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        discount_minor = self.discount_minor

        total_minor = self.total_minor

        pdf_url: None | str
        pdf_url = self.pdf_url

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        payments = []
        for payments_item_data in self.payments:
            payments_item = payments_item_data.to_dict()
            payments.append(payments_item)

        created_at = self.created_at.isoformat()

        order_id: None | str | Unset
        if isinstance(self.order_id, Unset):
            order_id = UNSET
        elif isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        credits_invoice_id: None | str | Unset
        if isinstance(self.credits_invoice_id, Unset):
            credits_invoice_id = UNSET
        elif isinstance(self.credits_invoice_id, UUID):
            credits_invoice_id = str(self.credits_invoice_id)
        else:
            credits_invoice_id = self.credits_invoice_id

        issued_at: None | str | Unset
        if isinstance(self.issued_at, Unset):
            issued_at = UNSET
        elif isinstance(self.issued_at, datetime.datetime):
            issued_at = self.issued_at.isoformat()
        else:
            issued_at = self.issued_at

        vat_check: dict[str, Any] | None | Unset
        if isinstance(self.vat_check, Unset):
            vat_check = UNSET
        elif isinstance(self.vat_check, InvoiceVatCheck):
            vat_check = self.vat_check.to_dict()
        else:
            vat_check = self.vat_check

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "document_type": document_type,
                "number": number,
                "status": status,
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "discount_minor": discount_minor,
                "total_minor": total_minor,
                "pdf_url": pdf_url,
                "lines": lines,
                "payments": payments,
                "created_at": created_at,
            }
        )
        if order_id is not UNSET:
            field_dict["order_id"] = order_id
        if credits_invoice_id is not UNSET:
            field_dict["credits_invoice_id"] = credits_invoice_id
        if issued_at is not UNSET:
            field_dict["issued_at"] = issued_at
        if vat_check is not UNSET:
            field_dict["vat_check"] = vat_check

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.invoice_line import InvoiceLine  # noqa: PLC0415
        from ..models.invoice_vat_check import InvoiceVatCheck  # noqa: PLC0415
        from ..models.payment import Payment  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        document_type = InvoiceDocumentType(d.pop("document_type"))

        number = d.pop("number")

        status = InvoiceStatus(d.pop("status"))

        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        discount_minor = d.pop("discount_minor")

        total_minor = d.pop("total_minor")

        def _parse_pdf_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        pdf_url = _parse_pdf_url(d.pop("pdf_url"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = InvoiceLine.from_dict(lines_item_data)

            lines.append(lines_item)

        payments = []
        _payments = d.pop("payments")
        for payments_item_data in _payments:
            payments_item = Payment.from_dict(payments_item_data)

            payments.append(payments_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        def _parse_credits_invoice_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credits_invoice_id_type_0 = UUID(data)

                return credits_invoice_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        credits_invoice_id = _parse_credits_invoice_id(d.pop("credits_invoice_id", UNSET))

        def _parse_issued_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                issued_at_type_0 = datetime.datetime.fromisoformat(data)

                return issued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        issued_at = _parse_issued_at(d.pop("issued_at", UNSET))

        def _parse_vat_check(data: object) -> InvoiceVatCheck | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                vat_check_type_0 = InvoiceVatCheck.from_dict(data)

                return vat_check_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(InvoiceVatCheck | None | Unset, data)

        vat_check = _parse_vat_check(d.pop("vat_check", UNSET))

        invoice = cls(
            id=id,
            document_type=document_type,
            number=number,
            status=status,
            currency=currency,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            discount_minor=discount_minor,
            total_minor=total_minor,
            pdf_url=pdf_url,
            lines=lines,
            payments=payments,
            created_at=created_at,
            order_id=order_id,
            credits_invoice_id=credits_invoice_id,
            issued_at=issued_at,
            vat_check=vat_check,
        )

        invoice.additional_properties = d
        return invoice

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
