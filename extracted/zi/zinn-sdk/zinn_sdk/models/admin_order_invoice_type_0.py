from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminOrderInvoiceType0")


@_attrs_define
class AdminOrderInvoiceType0:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        number (str):
        status (str):
        issue_date (datetime.date):
        total_minor (int):
        currency (str):
    """

    id: UUID
    number: str
    status: str
    issue_date: datetime.date
    total_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        number = self.number

        status = self.status

        issue_date = self.issue_date.isoformat()

        total_minor = self.total_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "number": number,
                "status": status,
                "issue_date": issue_date,
                "total_minor": total_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        number = d.pop("number")

        status = d.pop("status")

        issue_date = datetime.date.fromisoformat(d.pop("issue_date"))

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        admin_order_invoice_type_0 = cls(
            id=id,
            number=number,
            status=status,
            issue_date=issue_date,
            total_minor=total_minor,
            currency=currency,
        )

        admin_order_invoice_type_0.additional_properties = d
        return admin_order_invoice_type_0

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
