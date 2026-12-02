from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.impersonation_status_kind import ImpersonationStatusKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ImpersonationStatus")


@_attrs_define
class ImpersonationStatus:
    """The "am I impersonating?" status that drives the non-dismissable banner.

    Attributes:
        active (bool):
        actor (str | Unset): The real staff actor (`user:<id>`) when active.
        actor_email (str | Unset): The staff actor's e-mail, so the banner names a person rather than an id. Empty when
            inactive or when the actor is not a user.
        org_id (str | Unset):
        org_name (str | Unset):
        expires_at (datetime.datetime | None | Unset):
        session_id (str | Unset):
        kind (ImpersonationStatusKind | Unset): `support` — a staff member is viewing the customer's account (the non-
            dismissable staff banner). `delegated_sign_in` — the customer's OWN sign-in, handed over by the partner or
            reseller that manages them (a quiet "Signed in from …" notice, and signing out returns to the ordinary sign-in
            page). The grant is identical; the minting actor is audited either way.
        delegated_by (str | Unset): The partner's (or reseller's) name for `delegated_sign_in`, else "".
        delegated_return_url (str | Unset): For a partner's `delegated_sign_in`: the way back to the partner's own app
            (https, the partner's first registered return host, path `/`), shown as "Back to" and the partner's name; else
            "".
    """

    active: bool
    actor: str | Unset = UNSET
    actor_email: str | Unset = UNSET
    org_id: str | Unset = UNSET
    org_name: str | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    session_id: str | Unset = UNSET
    kind: ImpersonationStatusKind | Unset = UNSET
    delegated_by: str | Unset = UNSET
    delegated_return_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        active = self.active

        actor = self.actor

        actor_email = self.actor_email

        org_id = self.org_id

        org_name = self.org_name

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        session_id = self.session_id

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        delegated_by = self.delegated_by

        delegated_return_url = self.delegated_return_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "active": active,
            }
        )
        if actor is not UNSET:
            field_dict["actor"] = actor
        if actor_email is not UNSET:
            field_dict["actor_email"] = actor_email
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if session_id is not UNSET:
            field_dict["session_id"] = session_id
        if kind is not UNSET:
            field_dict["kind"] = kind
        if delegated_by is not UNSET:
            field_dict["delegated_by"] = delegated_by
        if delegated_return_url is not UNSET:
            field_dict["delegated_return_url"] = delegated_return_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active = d.pop("active")

        actor = d.pop("actor", UNSET)

        actor_email = d.pop("actor_email", UNSET)

        org_id = d.pop("org_id", UNSET)

        org_name = d.pop("org_name", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        session_id = d.pop("session_id", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: ImpersonationStatusKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ImpersonationStatusKind(_kind)

        delegated_by = d.pop("delegated_by", UNSET)

        delegated_return_url = d.pop("delegated_return_url", UNSET)

        impersonation_status = cls(
            active=active,
            actor=actor,
            actor_email=actor_email,
            org_id=org_id,
            org_name=org_name,
            expires_at=expires_at,
            session_id=session_id,
            kind=kind,
            delegated_by=delegated_by,
            delegated_return_url=delegated_return_url,
        )

        impersonation_status.additional_properties = d
        return impersonation_status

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
