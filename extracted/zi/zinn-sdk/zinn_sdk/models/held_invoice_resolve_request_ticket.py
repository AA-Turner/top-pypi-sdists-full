from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="HeldInvoiceResolveRequestTicket")


@_attrs_define
class HeldInvoiceResolveRequestTicket:
    """
    Attributes:
        subject (str):
        body (str):
        written_in (str | Unset):  Default: 'en'.
    """

    subject: str
    body: str
    written_in: str | Unset = "en"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        body = self.body

        written_in = self.written_in

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject": subject,
                "body": body,
            }
        )
        if written_in is not UNSET:
            field_dict["written_in"] = written_in

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject = d.pop("subject")

        body = d.pop("body")

        written_in = d.pop("written_in", UNSET)

        held_invoice_resolve_request_ticket = cls(
            subject=subject,
            body=body,
            written_in=written_in,
        )

        held_invoice_resolve_request_ticket.additional_properties = d
        return held_invoice_resolve_request_ticket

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
