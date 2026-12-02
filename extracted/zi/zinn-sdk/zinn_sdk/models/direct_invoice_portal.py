from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.direct_invoice_portal_direction import DirectInvoicePortalDirection
from ..models.direct_invoice_portal_status import DirectInvoicePortalStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.direct_invoice_portal_buyer import DirectInvoicePortalBuyer
    from ..models.direct_invoice_portal_labels import DirectInvoicePortalLabels
    from ..models.direct_invoice_portal_lines_item import DirectInvoicePortalLinesItem


T = TypeVar("T", bound="DirectInvoicePortal")


@_attrs_define
class DirectInvoicePortal:
    """One invoice as the person paying it reads it. Every string is already in their language; the page that renders this
    holds no copy of its own.

    ⛔ It carries no `internal_note`, no `created_by` and no `created_reason` — those are what we wrote about the
    recipient and who wrote it.

        Attributes:
            reference (str):
            status (DirectInvoicePortalStatus):
            currency (str):
            rails (list[str]): The payment methods this invoice may be settled on, in the order to show them, and filtered
                by its currency. Pass the chosen one back as `gateway` on the checkout call. Never empty — a registry that could
                not be read still offers the default, because "we could not read the providers" and "there is no way to pay
                this" are different things to tell somebody holding a bill.
            issue_date (datetime.date):
            buyer (DirectInvoicePortalBuyer):
            lines (list[DirectInvoicePortalLinesItem]):
            subtotal (str):
            tax_total (str):
            total (str):
            amount_due (str): Zero once paid. Computed, never stored — a page saying money is due beside a Paid badge is the
                worst thing this can render.
            amount_due_minor (int):
            labels (DirectInvoicePortalLabels): Every label on the document, in the reader's language.
            direction (DirectInvoicePortalDirection):
            payable (bool):
            due_date (datetime.date | None | Unset):
            due_date_display (str | Unset): The due date in the reader's own convention, already formatted.
            total_minor (int | Unset):
            notes (str | Unset):
            locale (str | Unset):
    """

    reference: str
    status: DirectInvoicePortalStatus
    currency: str
    rails: list[str]
    issue_date: datetime.date
    buyer: DirectInvoicePortalBuyer
    lines: list[DirectInvoicePortalLinesItem]
    subtotal: str
    tax_total: str
    total: str
    amount_due: str
    amount_due_minor: int
    labels: DirectInvoicePortalLabels
    direction: DirectInvoicePortalDirection
    payable: bool
    due_date: datetime.date | None | Unset = UNSET
    due_date_display: str | Unset = UNSET
    total_minor: int | Unset = UNSET
    notes: str | Unset = UNSET
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reference = self.reference

        status = self.status.value

        currency = self.currency

        rails = self.rails

        issue_date = self.issue_date.isoformat()

        buyer = self.buyer.to_dict()

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        subtotal = self.subtotal

        tax_total = self.tax_total

        total = self.total

        amount_due = self.amount_due

        amount_due_minor = self.amount_due_minor

        labels = self.labels.to_dict()

        direction = self.direction.value

        payable = self.payable

        due_date: None | str | Unset
        if isinstance(self.due_date, Unset):
            due_date = UNSET
        elif isinstance(self.due_date, datetime.date):
            due_date = self.due_date.isoformat()
        else:
            due_date = self.due_date

        due_date_display = self.due_date_display

        total_minor = self.total_minor

        notes = self.notes

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reference": reference,
                "status": status,
                "currency": currency,
                "rails": rails,
                "issue_date": issue_date,
                "buyer": buyer,
                "lines": lines,
                "subtotal": subtotal,
                "tax_total": tax_total,
                "total": total,
                "amount_due": amount_due,
                "amount_due_minor": amount_due_minor,
                "labels": labels,
                "direction": direction,
                "payable": payable,
            }
        )
        if due_date is not UNSET:
            field_dict["due_date"] = due_date
        if due_date_display is not UNSET:
            field_dict["due_date_display"] = due_date_display
        if total_minor is not UNSET:
            field_dict["total_minor"] = total_minor
        if notes is not UNSET:
            field_dict["notes"] = notes
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.direct_invoice_portal_buyer import DirectInvoicePortalBuyer  # noqa: PLC0415
        from ..models.direct_invoice_portal_labels import DirectInvoicePortalLabels  # noqa: PLC0415
        from ..models.direct_invoice_portal_lines_item import DirectInvoicePortalLinesItem  # noqa: PLC0415

        d = dict(src_dict)
        reference = d.pop("reference")

        status = DirectInvoicePortalStatus(d.pop("status"))

        currency = d.pop("currency")

        rails = cast(list[str], d.pop("rails"))

        issue_date = datetime.date.fromisoformat(d.pop("issue_date"))

        buyer = DirectInvoicePortalBuyer.from_dict(d.pop("buyer"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = DirectInvoicePortalLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        subtotal = d.pop("subtotal")

        tax_total = d.pop("tax_total")

        total = d.pop("total")

        amount_due = d.pop("amount_due")

        amount_due_minor = d.pop("amount_due_minor")

        labels = DirectInvoicePortalLabels.from_dict(d.pop("labels"))

        direction = DirectInvoicePortalDirection(d.pop("direction"))

        payable = d.pop("payable")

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

        due_date_display = d.pop("due_date_display", UNSET)

        total_minor = d.pop("total_minor", UNSET)

        notes = d.pop("notes", UNSET)

        locale = d.pop("locale", UNSET)

        direct_invoice_portal = cls(
            reference=reference,
            status=status,
            currency=currency,
            rails=rails,
            issue_date=issue_date,
            buyer=buyer,
            lines=lines,
            subtotal=subtotal,
            tax_total=tax_total,
            total=total,
            amount_due=amount_due,
            amount_due_minor=amount_due_minor,
            labels=labels,
            direction=direction,
            payable=payable,
            due_date=due_date,
            due_date_display=due_date_display,
            total_minor=total_minor,
            notes=notes,
            locale=locale,
        )

        direct_invoice_portal.additional_properties = d
        return direct_invoice_portal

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
