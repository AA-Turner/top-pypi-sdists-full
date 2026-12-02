from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerInvoiceBrandingWrite")


@_attrs_define
class ResellerInvoiceBrandingWrite:
    """The sentences you control on your own invoices. All optional; send an empty string to clear one.

    Attributes:
        footer_text (str | Unset): Small print at the foot of the document — typically your registered company name and
            number.
        payment_terms (str | Unset): When and how you expect to be paid.
        payment_details (str | Unset): Remittance details — account name, IBAN, BIC, a payment link. Line breaks are
            preserved exactly as you type them.
        support_contact (str | Unset): Where your client asks about this invoice.
    """

    footer_text: str | Unset = UNSET
    payment_terms: str | Unset = UNSET
    payment_details: str | Unset = UNSET
    support_contact: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        footer_text = self.footer_text

        payment_terms = self.payment_terms

        payment_details = self.payment_details

        support_contact = self.support_contact

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if footer_text is not UNSET:
            field_dict["footer_text"] = footer_text
        if payment_terms is not UNSET:
            field_dict["payment_terms"] = payment_terms
        if payment_details is not UNSET:
            field_dict["payment_details"] = payment_details
        if support_contact is not UNSET:
            field_dict["support_contact"] = support_contact

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        footer_text = d.pop("footer_text", UNSET)

        payment_terms = d.pop("payment_terms", UNSET)

        payment_details = d.pop("payment_details", UNSET)

        support_contact = d.pop("support_contact", UNSET)

        reseller_invoice_branding_write = cls(
            footer_text=footer_text,
            payment_terms=payment_terms,
            payment_details=payment_details,
            support_contact=support_contact,
        )

        reseller_invoice_branding_write.additional_properties = d
        return reseller_invoice_branding_write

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
