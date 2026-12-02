from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_status import OrderStatus

if TYPE_CHECKING:
    from ..models.admin_order_fulfilment_type_0 import AdminOrderFulfilmentType0
    from ..models.admin_order_invoice_type_0 import AdminOrderInvoiceType0
    from ..models.admin_order_line import AdminOrderLine
    from ..models.admin_order_payment import AdminOrderPayment


T = TypeVar("T", bound="AdminOrder")


@_attrs_define
class AdminOrder:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        human_ref (str): The reference the customer and the staff e-mails quote.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str):
        status (OrderStatus): An order's lifecycle state (docs/31 §4.3).
        currency (str):
        total_minor (int):
        line_count (int):
        fulfilment_status (None | str): The latest fulfilment run's status (pending, running, partial, completed,
            compensating, failed); null when none has started.
        placed_at (datetime.datetime | None):
        created_at (datetime.datetime):
        subtotal_minor (int):
        tax_minor (int):
        discount_minor (int):
        billing_country (None | str):
        updated_at (datetime.datetime):
        lines (list[AdminOrderLine]):
        payments (list[AdminOrderPayment]):
        fulfilment (AdminOrderFulfilmentType0 | None):
        invoice (AdminOrderInvoiceType0 | None):
    """

    id: UUID
    human_ref: str
    org_id: UUID
    org_name: str
    status: OrderStatus
    currency: str
    total_minor: int
    line_count: int
    fulfilment_status: None | str
    placed_at: datetime.datetime | None
    created_at: datetime.datetime
    subtotal_minor: int
    tax_minor: int
    discount_minor: int
    billing_country: None | str
    updated_at: datetime.datetime
    lines: list[AdminOrderLine]
    payments: list[AdminOrderPayment]
    fulfilment: AdminOrderFulfilmentType0 | None
    invoice: AdminOrderInvoiceType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_order_fulfilment_type_0 import AdminOrderFulfilmentType0  # noqa: PLC0415
        from ..models.admin_order_invoice_type_0 import AdminOrderInvoiceType0  # noqa: PLC0415

        id = str(self.id)

        human_ref = self.human_ref

        org_id = str(self.org_id)

        org_name = self.org_name

        status = self.status.value

        currency = self.currency

        total_minor = self.total_minor

        line_count = self.line_count

        fulfilment_status: None | str
        fulfilment_status = self.fulfilment_status

        placed_at: None | str
        if isinstance(self.placed_at, datetime.datetime):
            placed_at = self.placed_at.isoformat()
        else:
            placed_at = self.placed_at

        created_at = self.created_at.isoformat()

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        discount_minor = self.discount_minor

        billing_country: None | str
        billing_country = self.billing_country

        updated_at = self.updated_at.isoformat()

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        payments = []
        for payments_item_data in self.payments:
            payments_item = payments_item_data.to_dict()
            payments.append(payments_item)

        fulfilment: dict[str, Any] | None
        if isinstance(self.fulfilment, AdminOrderFulfilmentType0):
            fulfilment = self.fulfilment.to_dict()
        else:
            fulfilment = self.fulfilment

        invoice: dict[str, Any] | None
        if isinstance(self.invoice, AdminOrderInvoiceType0):
            invoice = self.invoice.to_dict()
        else:
            invoice = self.invoice

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "human_ref": human_ref,
                "org_id": org_id,
                "org_name": org_name,
                "status": status,
                "currency": currency,
                "total_minor": total_minor,
                "line_count": line_count,
                "fulfilment_status": fulfilment_status,
                "placed_at": placed_at,
                "created_at": created_at,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "discount_minor": discount_minor,
                "billing_country": billing_country,
                "updated_at": updated_at,
                "lines": lines,
                "payments": payments,
                "fulfilment": fulfilment,
                "invoice": invoice,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_order_fulfilment_type_0 import AdminOrderFulfilmentType0  # noqa: PLC0415
        from ..models.admin_order_invoice_type_0 import AdminOrderInvoiceType0  # noqa: PLC0415
        from ..models.admin_order_line import AdminOrderLine  # noqa: PLC0415
        from ..models.admin_order_payment import AdminOrderPayment  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        human_ref = d.pop("human_ref")

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        status = OrderStatus(d.pop("status"))

        currency = d.pop("currency")

        total_minor = d.pop("total_minor")

        line_count = d.pop("line_count")

        def _parse_fulfilment_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        fulfilment_status = _parse_fulfilment_status(d.pop("fulfilment_status"))

        def _parse_placed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                placed_at_type_0 = datetime.datetime.fromisoformat(data)

                return placed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        placed_at = _parse_placed_at(d.pop("placed_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        discount_minor = d.pop("discount_minor")

        def _parse_billing_country(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        billing_country = _parse_billing_country(d.pop("billing_country"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = AdminOrderLine.from_dict(lines_item_data)

            lines.append(lines_item)

        payments = []
        _payments = d.pop("payments")
        for payments_item_data in _payments:
            payments_item = AdminOrderPayment.from_dict(payments_item_data)

            payments.append(payments_item)

        def _parse_fulfilment(data: object) -> AdminOrderFulfilmentType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                fulfilment_type_0 = AdminOrderFulfilmentType0.from_dict(data)

                return fulfilment_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminOrderFulfilmentType0 | None, data)

        fulfilment = _parse_fulfilment(d.pop("fulfilment"))

        def _parse_invoice(data: object) -> AdminOrderInvoiceType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                invoice_type_0 = AdminOrderInvoiceType0.from_dict(data)

                return invoice_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminOrderInvoiceType0 | None, data)

        invoice = _parse_invoice(d.pop("invoice"))

        admin_order = cls(
            id=id,
            human_ref=human_ref,
            org_id=org_id,
            org_name=org_name,
            status=status,
            currency=currency,
            total_minor=total_minor,
            line_count=line_count,
            fulfilment_status=fulfilment_status,
            placed_at=placed_at,
            created_at=created_at,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            discount_minor=discount_minor,
            billing_country=billing_country,
            updated_at=updated_at,
            lines=lines,
            payments=payments,
            fulfilment=fulfilment,
            invoice=invoice,
        )

        admin_order.additional_properties = d
        return admin_order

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
