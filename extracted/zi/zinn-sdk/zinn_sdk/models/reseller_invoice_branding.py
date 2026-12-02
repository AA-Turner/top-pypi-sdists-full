from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerInvoiceBranding")


@_attrs_define
class ResellerInvoiceBranding:
    """How your invoices read, plus whether you issue under your own company at all.

    Attributes:
        configured (bool): False when your clients are still invoiced under Zinn Digital®, in which case there is
            nothing here to set.
        legal_entity_name (str): The company these invoices are issued by.
        footer_text (str):
        payment_terms (str):
        payment_details (str):
        support_contact (str):
    """

    configured: bool
    legal_entity_name: str
    footer_text: str
    payment_terms: str
    payment_details: str
    support_contact: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        legal_entity_name = self.legal_entity_name

        footer_text = self.footer_text

        payment_terms = self.payment_terms

        payment_details = self.payment_details

        support_contact = self.support_contact

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "legal_entity_name": legal_entity_name,
                "footer_text": footer_text,
                "payment_terms": payment_terms,
                "payment_details": payment_details,
                "support_contact": support_contact,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        legal_entity_name = d.pop("legal_entity_name")

        footer_text = d.pop("footer_text")

        payment_terms = d.pop("payment_terms")

        payment_details = d.pop("payment_details")

        support_contact = d.pop("support_contact")

        reseller_invoice_branding = cls(
            configured=configured,
            legal_entity_name=legal_entity_name,
            footer_text=footer_text,
            payment_terms=payment_terms,
            payment_details=payment_details,
            support_contact=support_contact,
        )

        reseller_invoice_branding.additional_properties = d
        return reseller_invoice_branding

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
