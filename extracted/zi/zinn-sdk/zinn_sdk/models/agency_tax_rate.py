from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyTaxRate")


@_attrs_define
class AgencyTaxRate:
    """One tax rate an agency charges. ⭐ `rate_bps` is integer **basis points** — 20% VAT is `2000`. Nothing on this path
    is a float.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str): What the document calls it. ⛔ Free text, not an enum: the line must read "VAT", "MwSt.", "TVA" or
                "Sales tax" depending on who is being invoiced.
            rate_bps (int):
            registration_number (str | Unset):
            note (str | Unset):
            is_default (bool | Unset):
    """

    id: UUID
    name: str
    rate_bps: int
    registration_number: str | Unset = UNSET
    note: str | Unset = UNSET
    is_default: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        rate_bps = self.rate_bps

        registration_number = self.registration_number

        note = self.note

        is_default = self.is_default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "rate_bps": rate_bps,
            }
        )
        if registration_number is not UNSET:
            field_dict["registration_number"] = registration_number
        if note is not UNSET:
            field_dict["note"] = note
        if is_default is not UNSET:
            field_dict["is_default"] = is_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        rate_bps = d.pop("rate_bps")

        registration_number = d.pop("registration_number", UNSET)

        note = d.pop("note", UNSET)

        is_default = d.pop("is_default", UNSET)

        agency_tax_rate = cls(
            id=id,
            name=name,
            rate_bps=rate_bps,
            registration_number=registration_number,
            note=note,
            is_default=is_default,
        )

        agency_tax_rate.additional_properties = d
        return agency_tax_rate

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
