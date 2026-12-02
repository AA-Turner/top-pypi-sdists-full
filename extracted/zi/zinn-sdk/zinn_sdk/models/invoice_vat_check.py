from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.invoice_vat_check_outcome import InvoiceVatCheckOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="InvoiceVatCheck")


@_attrs_define
class InvoiceVatCheck:
    """One VAT-number check as recorded (P1-159). `service` is the registry asked (`vies`), or `quote` for the answer a
    guest's quote already showed. `reference` is the registry's consultation number; VIES issues one only when the
    request names a requester EU VAT number, so it may be blank.

        Attributes:
            service (str | Unset):  Example: vies.
            outcome (InvoiceVatCheckOutcome | Unset):
            checked_at (datetime.datetime | Unset):
            country (str | Unset):  Example: DE.
            number (str | Unset):
            name (str | Unset):
            address (str | Unset):
            reference (str | Unset):
    """

    service: str | Unset = UNSET
    outcome: InvoiceVatCheckOutcome | Unset = UNSET
    checked_at: datetime.datetime | Unset = UNSET
    country: str | Unset = UNSET
    number: str | Unset = UNSET
    name: str | Unset = UNSET
    address: str | Unset = UNSET
    reference: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        service = self.service

        outcome: str | Unset = UNSET
        if not isinstance(self.outcome, Unset):
            outcome = self.outcome.value

        checked_at: str | Unset = UNSET
        if not isinstance(self.checked_at, Unset):
            checked_at = self.checked_at.isoformat()

        country = self.country

        number = self.number

        name = self.name

        address = self.address

        reference = self.reference

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if service is not UNSET:
            field_dict["service"] = service
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at
        if country is not UNSET:
            field_dict["country"] = country
        if number is not UNSET:
            field_dict["number"] = number
        if name is not UNSET:
            field_dict["name"] = name
        if address is not UNSET:
            field_dict["address"] = address
        if reference is not UNSET:
            field_dict["reference"] = reference

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        service = d.pop("service", UNSET)

        _outcome = d.pop("outcome", UNSET)
        outcome: InvoiceVatCheckOutcome | Unset
        if isinstance(_outcome, Unset):
            outcome = UNSET
        else:
            outcome = InvoiceVatCheckOutcome(_outcome)

        _checked_at = d.pop("checked_at", UNSET)
        checked_at: datetime.datetime | Unset
        if isinstance(_checked_at, Unset):
            checked_at = UNSET
        else:
            checked_at = datetime.datetime.fromisoformat(_checked_at)

        country = d.pop("country", UNSET)

        number = d.pop("number", UNSET)

        name = d.pop("name", UNSET)

        address = d.pop("address", UNSET)

        reference = d.pop("reference", UNSET)

        invoice_vat_check = cls(
            service=service,
            outcome=outcome,
            checked_at=checked_at,
            country=country,
            number=number,
            name=name,
            address=address,
            reference=reference,
        )

        invoice_vat_check.additional_properties = d
        return invoice_vat_check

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
