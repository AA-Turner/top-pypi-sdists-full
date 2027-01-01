from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TokenExchangeForm")


@_attrs_define
class TokenExchangeForm:
    """A token exchange request (RFC 8693 §2.1): any other parameter is refused.

    Attributes:
        grant_type (str): `urn:ietf:params:oauth:grant-type:token-exchange`, the only grant supported.
        subject_token (str): The Clerk credential (a session token, an API key, an M2M token `mt_…` or an OAuth access
            token), or a grant's ID.
        subject_token_type (str): `urn:olyzon:token-type:clerk` for every Clerk credential, `urn:olyzon:token-
            type:grant` for a grant.
        actor_token (str | Unset): The actor's own session, bound to the proof's key: a grant's actor (spec §6.3),
            or the service a third-party OAuth token was issued for, or an API key sent to.
        actor_token_type (str | Unset): With `actor_token`: `urn:ietf:params:oauth:token-type:access_token`.
        audience (str | Unset): A grant only: the one service the session is for, by registry name (RFC 8693 §2.1).
        requested_token_type (str | Unset): `urn:ietf:params:oauth:token-type:access_token` if given: the session is the
            only token issued.
        org_id (str | Unset): The workspace (Clerk org) to act in: required, except with an org API key (its own org).
    """

    grant_type: str
    subject_token: str
    subject_token_type: str
    actor_token: str | Unset = UNSET
    actor_token_type: str | Unset = UNSET
    audience: str | Unset = UNSET
    requested_token_type: str | Unset = UNSET
    org_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        grant_type = self.grant_type

        subject_token = self.subject_token

        subject_token_type = self.subject_token_type

        actor_token = self.actor_token

        actor_token_type = self.actor_token_type

        audience = self.audience

        requested_token_type = self.requested_token_type

        org_id = self.org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "grant_type": grant_type,
                "subject_token": subject_token,
                "subject_token_type": subject_token_type,
            }
        )
        if actor_token is not UNSET:
            field_dict["actor_token"] = actor_token
        if actor_token_type is not UNSET:
            field_dict["actor_token_type"] = actor_token_type
        if audience is not UNSET:
            field_dict["audience"] = audience
        if requested_token_type is not UNSET:
            field_dict["requested_token_type"] = requested_token_type
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        grant_type = d.pop("grant_type")

        subject_token = d.pop("subject_token")

        subject_token_type = d.pop("subject_token_type")

        actor_token = d.pop("actor_token", UNSET)

        actor_token_type = d.pop("actor_token_type", UNSET)

        audience = d.pop("audience", UNSET)

        requested_token_type = d.pop("requested_token_type", UNSET)

        org_id = d.pop("org_id", UNSET)

        token_exchange_form = cls(
            grant_type=grant_type,
            subject_token=subject_token,
            subject_token_type=subject_token_type,
            actor_token=actor_token,
            actor_token_type=actor_token_type,
            audience=audience,
            requested_token_type=requested_token_type,
            org_id=org_id,
        )

        token_exchange_form.additional_properties = d
        return token_exchange_form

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
