from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_return_filing_create_return_type import TaxReturnFilingCreateReturnType
from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxReturnFilingCreate")


@_attrs_define
class TaxReturnFilingCreate:
    """
    Attributes:
        return_type (TaxReturnFilingCreateReturnType):
        net_minor (int): ⛔ The total you **submitted**. Refused with a 422 if it is not what the period computes to
            right now: the invoice sweep runs every two minutes, so without this the platform could record a figure that was
            never on screen and never typed into the portal.
        vat_minor (int):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        year (int | Unset):
        quarter (int | Unset):
        reference (str | Unset):
        notes (str | Unset):
    """

    return_type: TaxReturnFilingCreateReturnType
    net_minor: int
    vat_minor: int
    from_: datetime.date | Unset = UNSET
    to: datetime.date | Unset = UNSET
    year: int | Unset = UNSET
    quarter: int | Unset = UNSET
    reference: str | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return_type = self.return_type.value

        net_minor = self.net_minor

        vat_minor = self.vat_minor

        from_: str | Unset = UNSET
        if not isinstance(self.from_, Unset):
            from_ = self.from_.isoformat()

        to: str | Unset = UNSET
        if not isinstance(self.to, Unset):
            to = self.to.isoformat()

        year = self.year

        quarter = self.quarter

        reference = self.reference

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "return_type": return_type,
                "net_minor": net_minor,
                "vat_minor": vat_minor,
            }
        )
        if from_ is not UNSET:
            field_dict["from"] = from_
        if to is not UNSET:
            field_dict["to"] = to
        if year is not UNSET:
            field_dict["year"] = year
        if quarter is not UNSET:
            field_dict["quarter"] = quarter
        if reference is not UNSET:
            field_dict["reference"] = reference
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        return_type = TaxReturnFilingCreateReturnType(d.pop("return_type"))

        net_minor = d.pop("net_minor")

        vat_minor = d.pop("vat_minor")

        _from_ = d.pop("from", UNSET)
        from_: datetime.date | Unset
        if isinstance(_from_, Unset):
            from_ = UNSET
        else:
            from_ = datetime.date.fromisoformat(_from_)

        _to = d.pop("to", UNSET)
        to: datetime.date | Unset
        if isinstance(_to, Unset):
            to = UNSET
        else:
            to = datetime.date.fromisoformat(_to)

        year = d.pop("year", UNSET)

        quarter = d.pop("quarter", UNSET)

        reference = d.pop("reference", UNSET)

        notes = d.pop("notes", UNSET)

        tax_return_filing_create = cls(
            return_type=return_type,
            net_minor=net_minor,
            vat_minor=vat_minor,
            from_=from_,
            to=to,
            year=year,
            quarter=quarter,
            reference=reference,
            notes=notes,
        )

        tax_return_filing_create.additional_properties = d
        return tax_return_filing_create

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
