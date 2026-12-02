from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_verification_subject_kind import MarketplaceVerificationSubjectKind
from ..models.marketplace_verification_subject_state import MarketplaceVerificationSubjectState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVerificationSubject")


@_attrs_define
class MarketplaceVerificationSubject:
    """
    Attributes:
        id (UUID):
        kind (MarketplaceVerificationSubjectKind): Why a natural person appears on the file. `primary` is the individual
            themselves, or the person authorised to act for a company; `beneficial_owner` is a holder of more than 25%. One
            person can be both.
        full_name (str):
        is_authorised (bool): The person authorised to act. An individual is trivially that person.
        state (MarketplaceVerificationSubjectState):
        ownership_percent (int | None | Unset): Null on the individual track and for a pure authorised signatory. A
            holding of 25% or less is refused rather than recorded.
        first_name (str | Unset): DAC7 given name. Blank when not supplied.
        last_name (str | Unset): DAC7 family name. Blank when not supplied.
        date_of_birth (datetime.date | None | Unset): DAC7 date of birth. Null when not supplied.
        identity_verified (bool | Unset): This person holds a valid identity check (verified, document not expired). The
            screen offers "Verify your ID" only to a person for whom this is false.
        rejection_reason (str | Unset):
    """

    id: UUID
    kind: MarketplaceVerificationSubjectKind
    full_name: str
    is_authorised: bool
    state: MarketplaceVerificationSubjectState
    ownership_percent: int | None | Unset = UNSET
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    date_of_birth: datetime.date | None | Unset = UNSET
    identity_verified: bool | Unset = UNSET
    rejection_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        full_name = self.full_name

        is_authorised = self.is_authorised

        state = self.state.value

        ownership_percent: int | None | Unset
        if isinstance(self.ownership_percent, Unset):
            ownership_percent = UNSET
        else:
            ownership_percent = self.ownership_percent

        first_name = self.first_name

        last_name = self.last_name

        date_of_birth: None | str | Unset
        if isinstance(self.date_of_birth, Unset):
            date_of_birth = UNSET
        elif isinstance(self.date_of_birth, datetime.date):
            date_of_birth = self.date_of_birth.isoformat()
        else:
            date_of_birth = self.date_of_birth

        identity_verified = self.identity_verified

        rejection_reason = self.rejection_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "full_name": full_name,
                "is_authorised": is_authorised,
                "state": state,
            }
        )
        if ownership_percent is not UNSET:
            field_dict["ownership_percent"] = ownership_percent
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if date_of_birth is not UNSET:
            field_dict["date_of_birth"] = date_of_birth
        if identity_verified is not UNSET:
            field_dict["identity_verified"] = identity_verified
        if rejection_reason is not UNSET:
            field_dict["rejection_reason"] = rejection_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = MarketplaceVerificationSubjectKind(d.pop("kind"))

        full_name = d.pop("full_name")

        is_authorised = d.pop("is_authorised")

        state = MarketplaceVerificationSubjectState(d.pop("state"))

        def _parse_ownership_percent(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        ownership_percent = _parse_ownership_percent(d.pop("ownership_percent", UNSET))

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        def _parse_date_of_birth(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                date_of_birth_type_0 = datetime.date.fromisoformat(data)

                return date_of_birth_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        date_of_birth = _parse_date_of_birth(d.pop("date_of_birth", UNSET))

        identity_verified = d.pop("identity_verified", UNSET)

        rejection_reason = d.pop("rejection_reason", UNSET)

        marketplace_verification_subject = cls(
            id=id,
            kind=kind,
            full_name=full_name,
            is_authorised=is_authorised,
            state=state,
            ownership_percent=ownership_percent,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
            identity_verified=identity_verified,
            rejection_reason=rejection_reason,
        )

        marketplace_verification_subject.additional_properties = d
        return marketplace_verification_subject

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
