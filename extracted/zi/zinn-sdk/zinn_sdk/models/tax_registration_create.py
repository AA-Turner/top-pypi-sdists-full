from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_scheme import TaxScheme
from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxRegistrationCreate")


@_attrs_define
class TaxRegistrationCreate:
    """
    Attributes:
        jurisdiction (str):  Example: GB.
        scheme (TaxScheme): Which VAT scheme a registration is under. ⛔ The two OSS values are **pan-EU** — one
            registration covering every member state — so they are filed under jurisdiction `EU`, never under a member
            state. `non_union_oss` is the scheme a non-EU business uses; it is the one the owner ruled on 2026-08-04 to
            register for, in Ireland.
        number (str):  Example: GB123456789.
        effective_from (datetime.date):
        effective_to (datetime.date | None | Unset):
    """

    jurisdiction: str
    scheme: TaxScheme
    number: str
    effective_from: datetime.date
    effective_to: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        jurisdiction = self.jurisdiction

        scheme = self.scheme.value

        number = self.number

        effective_from = self.effective_from.isoformat()

        effective_to: None | str | Unset
        if isinstance(self.effective_to, Unset):
            effective_to = UNSET
        elif isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "jurisdiction": jurisdiction,
                "scheme": scheme,
                "number": number,
                "effective_from": effective_from,
            }
        )
        if effective_to is not UNSET:
            field_dict["effective_to"] = effective_to

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        jurisdiction = d.pop("jurisdiction")

        scheme = TaxScheme(d.pop("scheme"))

        number = d.pop("number")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        def _parse_effective_to(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        effective_to = _parse_effective_to(d.pop("effective_to", UNSET))

        tax_registration_create = cls(
            jurisdiction=jurisdiction,
            scheme=scheme,
            number=number,
            effective_from=effective_from,
            effective_to=effective_to,
        )

        tax_registration_create.additional_properties = d
        return tax_registration_create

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
