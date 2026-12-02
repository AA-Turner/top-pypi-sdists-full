from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyTaxRateWrite")


@_attrs_define
class AgencyTaxRateWrite:
    """
    Attributes:
        name (str | Unset):
        rate_bps (int | Unset):
        registration_number (str | Unset):
        note (str | Unset):
        is_default (bool | Unset):
    """

    name: str | Unset = UNSET
    rate_bps: int | Unset = UNSET
    registration_number: str | Unset = UNSET
    note: str | Unset = UNSET
    is_default: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        rate_bps = self.rate_bps

        registration_number = self.registration_number

        note = self.note

        is_default = self.is_default

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if rate_bps is not UNSET:
            field_dict["rate_bps"] = rate_bps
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
        name = d.pop("name", UNSET)

        rate_bps = d.pop("rate_bps", UNSET)

        registration_number = d.pop("registration_number", UNSET)

        note = d.pop("note", UNSET)

        is_default = d.pop("is_default", UNSET)

        agency_tax_rate_write = cls(
            name=name,
            rate_bps=rate_bps,
            registration_number=registration_number,
            note=note,
            is_default=is_default,
        )

        return agency_tax_rate_write
