from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_scheme import TaxScheme

T = TypeVar("T", bound="TaxRegistration")


@_attrs_define
class TaxRegistration:
    """One dated VAT/OSS registration held by the selling legal entity (docs/34 §2.1).

    Attributes:
        id (UUID):
        jurisdiction (str): A two-letter country code, **or** the literal `EU` for an OSS scheme. `EU` is not a country:
            it means "we may charge the buyer's own member-state rate", which is why rates are never stored against it.
        scheme (TaxScheme): Which VAT scheme a registration is under. ⛔ The two OSS values are **pan-EU** — one
            registration covering every member state — so they are filed under jurisdiction `EU`, never under a member
            state. `non_union_oss` is the scheme a non-EU business uses; it is the one the owner ruled on 2026-08-04 to
            register for, in Ireland.
        number (str): The registration number, normalised (spaces, dots and hyphens stripped, upper-cased) so `GB 123
            4567 89` and `GB123456789` cannot both exist. ⛔ For an OSS scheme this is a **scheme ID**, not a VAT number — it
            identifies us to the member state of identification and must never be printed on an invoice as a VAT
            registration number.
        effective_from (datetime.date): First day the registration applies. Invoices issued before it do not move.
        effective_to (datetime.date | None): Last day it applies, or `null` while still in force.
        in_force (bool): Computed against today, so the console never has to re-implement the date comparison and
            disagree with the engine about whether VAT is on.
    """

    id: UUID
    jurisdiction: str
    scheme: TaxScheme
    number: str
    effective_from: datetime.date
    effective_to: datetime.date | None
    in_force: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        jurisdiction = self.jurisdiction

        scheme = self.scheme.value

        number = self.number

        effective_from = self.effective_from.isoformat()

        effective_to: None | str
        if isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        in_force = self.in_force

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "jurisdiction": jurisdiction,
                "scheme": scheme,
                "number": number,
                "effective_from": effective_from,
                "effective_to": effective_to,
                "in_force": in_force,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        jurisdiction = d.pop("jurisdiction")

        scheme = TaxScheme(d.pop("scheme"))

        number = d.pop("number")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        def _parse_effective_to(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        effective_to = _parse_effective_to(d.pop("effective_to"))

        in_force = d.pop("in_force")

        tax_registration = cls(
            id=id,
            jurisdiction=jurisdiction,
            scheme=scheme,
            number=number,
            effective_from=effective_from,
            effective_to=effective_to,
            in_force=in_force,
        )

        tax_registration.additional_properties = d
        return tax_registration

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
