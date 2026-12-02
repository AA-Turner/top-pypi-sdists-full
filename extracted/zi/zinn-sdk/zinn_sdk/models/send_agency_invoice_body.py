from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SendAgencyInvoiceBody")


@_attrs_define
class SendAgencyInvoiceBody:
    """
    Attributes:
        to (str | Unset): Where to send it. Defaults to the client's stored email.
        locale (str | Unset): Which language to render in. Defaults to the client's locale — an agency in Berlin
            invoicing a French client sends a French invoice.
        note (str | Unset): A covering line to put above the amount.
    """

    to: str | Unset = UNSET
    locale: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        to = self.to

        locale = self.locale

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if to is not UNSET:
            field_dict["to"] = to
        if locale is not UNSET:
            field_dict["locale"] = locale
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to = d.pop("to", UNSET)

        locale = d.pop("locale", UNSET)

        note = d.pop("note", UNSET)

        send_agency_invoice_body = cls(
            to=to,
            locale=locale,
            note=note,
        )

        send_agency_invoice_body.additional_properties = d
        return send_agency_invoice_body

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
