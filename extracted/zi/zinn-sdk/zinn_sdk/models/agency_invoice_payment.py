from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_invoice_payment_method import AgencyInvoicePaymentMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoicePayment")


@_attrs_define
class AgencyInvoicePayment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        amount_minor (int):
        currency (str):
        method (AgencyInvoicePaymentMethod):
        provider_code (str | Unset): Which of the agency's own gateways collected it. Empty when the agency recorded the
            payment by hand.
        received_at (datetime.datetime | Unset):
        note (str | Unset):
    """

    id: UUID
    amount_minor: int
    currency: str
    method: AgencyInvoicePaymentMethod
    provider_code: str | Unset = UNSET
    received_at: datetime.datetime | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        amount_minor = self.amount_minor

        currency = self.currency

        method = self.method.value

        provider_code = self.provider_code

        received_at: str | Unset = UNSET
        if not isinstance(self.received_at, Unset):
            received_at = self.received_at.isoformat()

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "amount_minor": amount_minor,
                "currency": currency,
                "method": method,
            }
        )
        if provider_code is not UNSET:
            field_dict["provider_code"] = provider_code
        if received_at is not UNSET:
            field_dict["received_at"] = received_at
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        method = AgencyInvoicePaymentMethod(d.pop("method"))

        provider_code = d.pop("provider_code", UNSET)

        _received_at = d.pop("received_at", UNSET)
        received_at: datetime.datetime | Unset
        if isinstance(_received_at, Unset):
            received_at = UNSET
        else:
            received_at = datetime.datetime.fromisoformat(_received_at)

        note = d.pop("note", UNSET)

        agency_invoice_payment = cls(
            id=id,
            amount_minor=amount_minor,
            currency=currency,
            method=method,
            provider_code=provider_code,
            received_at=received_at,
            note=note,
        )

        agency_invoice_payment.additional_properties = d
        return agency_invoice_payment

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
