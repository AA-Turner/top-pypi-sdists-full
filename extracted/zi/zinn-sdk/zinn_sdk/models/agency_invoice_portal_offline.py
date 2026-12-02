from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoicePortalOffline")


@_attrs_define
class AgencyInvoicePortalOffline:
    """How to pay when the agency has connected no gateway — their own written payment instructions and contact address,
    frozen onto the document. ⭐ A payment page that offered nothing to such an agency's client would be useless to them.

        Attributes:
            payment_instructions (str | Unset):
            contact_email (str | Unset):
    """

    payment_instructions: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payment_instructions = self.payment_instructions

        contact_email = self.contact_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if payment_instructions is not UNSET:
            field_dict["payment_instructions"] = payment_instructions
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        payment_instructions = d.pop("payment_instructions", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        agency_invoice_portal_offline = cls(
            payment_instructions=payment_instructions,
            contact_email=contact_email,
        )

        agency_invoice_portal_offline.additional_properties = d
        return agency_invoice_portal_offline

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
