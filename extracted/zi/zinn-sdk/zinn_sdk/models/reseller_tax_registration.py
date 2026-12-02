from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.reseller_tax_registration_scheme import ResellerTaxRegistrationScheme
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerTaxRegistration")


@_attrs_define
class ResellerTaxRegistration:
    """
    Attributes:
        jurisdiction (str): ISO country code of the registration — or `EU` for the Union one-stop-shop, which is a
            scheme rather than a member state. Example: GB.
        number (str): Your VAT registration number, as it must appear on an invoice. Checked for shape only — we do not
            verify that it exists, and a number that does not will still charge your clients VAT. Example: GB123456789.
        effective_from (datetime.date): The date the registration takes effect. Required and never defaulted to today:
            the date your tax authority gave you is usually not the day you enter it here, and guessing it either charges
            VAT for a period you were not liable for or misses one you were.
        id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        scheme (ResellerTaxRegistrationScheme | Unset):  Default: ResellerTaxRegistrationScheme.STANDARD.
        effective_to (datetime.date | None | Unset): The date it ended, or `null` while still in force.
        in_force (bool | Unset): Whether this registration is in force today.
        created_at (datetime.datetime | Unset):
    """

    jurisdiction: str
    number: str
    effective_from: datetime.date
    id: UUID | Unset = UNSET
    scheme: ResellerTaxRegistrationScheme | Unset = ResellerTaxRegistrationScheme.STANDARD
    effective_to: datetime.date | None | Unset = UNSET
    in_force: bool | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        jurisdiction = self.jurisdiction

        number = self.number

        effective_from = self.effective_from.isoformat()

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        scheme: str | Unset = UNSET
        if not isinstance(self.scheme, Unset):
            scheme = self.scheme.value

        effective_to: None | str | Unset
        if isinstance(self.effective_to, Unset):
            effective_to = UNSET
        elif isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        in_force = self.in_force

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "jurisdiction": jurisdiction,
                "number": number,
                "effective_from": effective_from,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if scheme is not UNSET:
            field_dict["scheme"] = scheme
        if effective_to is not UNSET:
            field_dict["effective_to"] = effective_to
        if in_force is not UNSET:
            field_dict["in_force"] = in_force
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        jurisdiction = d.pop("jurisdiction")

        number = d.pop("number")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        _scheme = d.pop("scheme", UNSET)
        scheme: ResellerTaxRegistrationScheme | Unset
        if isinstance(_scheme, Unset):
            scheme = UNSET
        else:
            scheme = ResellerTaxRegistrationScheme(_scheme)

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

        in_force = d.pop("in_force", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        reseller_tax_registration = cls(
            jurisdiction=jurisdiction,
            number=number,
            effective_from=effective_from,
            id=id,
            scheme=scheme,
            effective_to=effective_to,
            in_force=in_force,
            created_at=created_at,
        )

        return reseller_tax_registration
