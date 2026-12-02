from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.agency_invoice_payment_write_method import AgencyInvoicePaymentWriteMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoicePaymentWrite")


@_attrs_define
class AgencyInvoicePaymentWrite:
    """
    Attributes:
        amount_minor (int | Unset): Defaults to the outstanding balance.
        method (AgencyInvoicePaymentWriteMethod | Unset):
        note (str | Unset):
    """

    amount_minor: int | Unset = UNSET
    method: AgencyInvoicePaymentWriteMethod | Unset = UNSET
    note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        method: str | Unset = UNSET
        if not isinstance(self.method, Unset):
            method = self.method.value

        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if method is not UNSET:
            field_dict["method"] = method
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor", UNSET)

        _method = d.pop("method", UNSET)
        method: AgencyInvoicePaymentWriteMethod | Unset
        if isinstance(_method, Unset):
            method = UNSET
        else:
            method = AgencyInvoicePaymentWriteMethod(_method)

        note = d.pop("note", UNSET)

        agency_invoice_payment_write = cls(
            amount_minor=amount_minor,
            method=method,
            note=note,
        )

        return agency_invoice_payment_write
