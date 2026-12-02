from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.registrant_email_verification_state import RegistrantEmailVerificationState

T = TypeVar("T", bound="RegistrantEmailVerification")


@_attrs_define
class RegistrantEmailVerification:
    """One domain whose registrant email address the registrar has not confirmed.

    Attributes:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str):
        email (str): The address the registrar sent its confirmation link to.
        state (RegistrantEmailVerificationState): `suspended`: the deadline passed and the registry has suspended the
            name.
        deadline_at (datetime.datetime | None): When the registry suspends the name if the address is still unconfirmed.
        checked_at (datetime.datetime): When the registrar was last asked.
        resent_at (datetime.datetime | None): When you last asked for the email again, if you have.
        resend_available_at (datetime.datetime | None): When the next resend is allowed; `null` when it is allowed now.
        domains_sharing_email (int): How many of your domains use this address, this one included. The registrar checks
            an address, not a domain, so one resend restarts the check on every one of them.
    """

    domain_id: UUID
    fqdn: str
    email: str
    state: RegistrantEmailVerificationState
    deadline_at: datetime.datetime | None
    checked_at: datetime.datetime
    resent_at: datetime.datetime | None
    resend_available_at: datetime.datetime | None
    domains_sharing_email: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        email = self.email

        state = self.state.value

        deadline_at: None | str
        if isinstance(self.deadline_at, datetime.datetime):
            deadline_at = self.deadline_at.isoformat()
        else:
            deadline_at = self.deadline_at

        checked_at = self.checked_at.isoformat()

        resent_at: None | str
        if isinstance(self.resent_at, datetime.datetime):
            resent_at = self.resent_at.isoformat()
        else:
            resent_at = self.resent_at

        resend_available_at: None | str
        if isinstance(self.resend_available_at, datetime.datetime):
            resend_available_at = self.resend_available_at.isoformat()
        else:
            resend_available_at = self.resend_available_at

        domains_sharing_email = self.domains_sharing_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "email": email,
                "state": state,
                "deadline_at": deadline_at,
                "checked_at": checked_at,
                "resent_at": resent_at,
                "resend_available_at": resend_available_at,
                "domains_sharing_email": domains_sharing_email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        email = d.pop("email")

        state = RegistrantEmailVerificationState(d.pop("state"))

        def _parse_deadline_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deadline_at_type_0 = datetime.datetime.fromisoformat(data)

                return deadline_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        deadline_at = _parse_deadline_at(d.pop("deadline_at"))

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        def _parse_resent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resent_at_type_0 = datetime.datetime.fromisoformat(data)

                return resent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resent_at = _parse_resent_at(d.pop("resent_at"))

        def _parse_resend_available_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resend_available_at_type_0 = datetime.datetime.fromisoformat(data)

                return resend_available_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resend_available_at = _parse_resend_available_at(d.pop("resend_available_at"))

        domains_sharing_email = d.pop("domains_sharing_email")

        registrant_email_verification = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            email=email,
            state=state,
            deadline_at=deadline_at,
            checked_at=checked_at,
            resent_at=resent_at,
            resend_available_at=resend_available_at,
            domains_sharing_email=domains_sharing_email,
        )

        registrant_email_verification.additional_properties = d
        return registrant_email_verification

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
