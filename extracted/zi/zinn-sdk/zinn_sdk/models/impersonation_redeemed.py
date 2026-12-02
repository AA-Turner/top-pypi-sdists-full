from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.impersonation_redeemed_kind import ImpersonationRedeemedKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ImpersonationRedeemed")


@_attrs_define
class ImpersonationRedeemed:
    """The customer session token for a redeemed grant — the only place a grant token is ever returned. Confined to
    `org_id`, and dead the moment the session is ended.

        Attributes:
            token (str): The customer session bearer token (carries the staff `act` claim).
            expires_at (datetime.datetime):
            session_id (str):
            org_id (str): The single org this grant is good for.
            org_name (str):
            actor (str): The real staff actor (`user:<id>`), for the banner.
            kind (ImpersonationRedeemedKind | Unset): `support` — a staff member is viewing the customer's account (the non-
                dismissable staff banner). `delegated_sign_in` — the customer's OWN sign-in, handed over by the partner or
                reseller that manages them (a quiet "Signed in from …" notice, and signing out returns to the ordinary sign-in
                page). The grant is identical; the minting actor is audited either way.
            delegated_by (str | Unset): The partner's (or reseller's) name for `delegated_sign_in`, else "".
            delegated_return_url (str | Unset): For a partner's `delegated_sign_in`: the way back to the partner's own app
                (https, the partner's first registered return host, path `/`), shown as "Back to" and the partner's name; else
                "".
    """

    token: str
    expires_at: datetime.datetime
    session_id: str
    org_id: str
    org_name: str
    actor: str
    kind: ImpersonationRedeemedKind | Unset = UNSET
    delegated_by: str | Unset = UNSET
    delegated_return_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        expires_at = self.expires_at.isoformat()

        session_id = self.session_id

        org_id = self.org_id

        org_name = self.org_name

        actor = self.actor

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        delegated_by = self.delegated_by

        delegated_return_url = self.delegated_return_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "expires_at": expires_at,
                "session_id": session_id,
                "org_id": org_id,
                "org_name": org_name,
                "actor": actor,
            }
        )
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
        token = d.pop("token")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        session_id = d.pop("session_id")

        org_id = d.pop("org_id")

        org_name = d.pop("org_name")

        actor = d.pop("actor")

        _kind = d.pop("kind", UNSET)
        kind: ImpersonationRedeemedKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ImpersonationRedeemedKind(_kind)

        delegated_by = d.pop("delegated_by", UNSET)

        delegated_return_url = d.pop("delegated_return_url", UNSET)

        impersonation_redeemed = cls(
            token=token,
            expires_at=expires_at,
            session_id=session_id,
            org_id=org_id,
            org_name=org_name,
            actor=actor,
            kind=kind,
            delegated_by=delegated_by,
            delegated_return_url=delegated_return_url,
        )

        impersonation_redeemed.additional_properties = d
        return impersonation_redeemed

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
