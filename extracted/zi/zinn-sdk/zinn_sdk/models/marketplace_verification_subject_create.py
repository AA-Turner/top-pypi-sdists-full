from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_subject_kind import MarketplaceVerificationSubjectKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerificationSubjectCreate")


@_attrs_define
class MarketplaceVerificationSubjectCreate:
    """
    Attributes:
        kind (MarketplaceVerificationSubjectKind): Why a natural person appears on the file. `primary` is the individual
            themselves, or the person authorised to act for a company; `beneficial_owner` is a holder of more than 25%. One
            person can be both.
        full_name (str):
        ownership_percent (int | Unset):
        is_authorised (bool | Unset):
        first_name (str | Unset): DAC7 reports an individual seller's name as separate elements (docs/298 §2a). ⭐ Beside
            `full_name`, not instead of it: that is the name as it appears on the identity DOCUMENT, which is what a
            reviewer compares against a passport, and the two can legitimately differ.
        last_name (str | Unset):
        date_of_birth (datetime.date | Unset): ⛔ Mandatory in HMRC's schema for an individual seller —
            `PersonParty_Type` declares `BirthInfo` without `minOccurs="0"` — so a file without one produces a return HMRC
            rejects. Accepted for any subject and required only on the individual track: a company's beneficial owner is
            never reported, and demanding their date of birth would collect a person's data for no lawful purpose.
    """

    kind: MarketplaceVerificationSubjectKind
    full_name: str
    ownership_percent: int | Unset = UNSET
    is_authorised: bool | Unset = UNSET
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    date_of_birth: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        full_name = self.full_name

        ownership_percent = self.ownership_percent

        is_authorised = self.is_authorised

        first_name = self.first_name

        last_name = self.last_name

        date_of_birth: str | Unset = UNSET
        if not isinstance(self.date_of_birth, Unset):
            date_of_birth = self.date_of_birth.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "full_name": full_name,
            }
        )
        if ownership_percent is not UNSET:
            field_dict["ownership_percent"] = ownership_percent
        if is_authorised is not UNSET:
            field_dict["is_authorised"] = is_authorised
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if date_of_birth is not UNSET:
            field_dict["date_of_birth"] = date_of_birth

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = MarketplaceVerificationSubjectKind(d.pop("kind"))

        full_name = d.pop("full_name")

        ownership_percent = d.pop("ownership_percent", UNSET)

        is_authorised = d.pop("is_authorised", UNSET)

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        _date_of_birth = d.pop("date_of_birth", UNSET)
        date_of_birth: datetime.date | Unset
        if isinstance(_date_of_birth, Unset):
            date_of_birth = UNSET
        else:
            date_of_birth = datetime.date.fromisoformat(_date_of_birth)

        marketplace_verification_subject_create = cls(
            kind=kind,
            full_name=full_name,
            ownership_percent=ownership_percent,
            is_authorised=is_authorised,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
        )

        marketplace_verification_subject_create.additional_properties = d
        return marketplace_verification_subject_create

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
