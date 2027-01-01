from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreatedApiKey")


@_attrs_define
class CreatedApiKey:
    """A key just created, with its secret: in this answer only, never again.

    Attributes:
        id (str): An API key's ID: Clerk's.
        name (str): What a key is called, for the people who see it listed. Not blank.
        scopes (list[str]): What it may do. A person's key without any acts with everything its
            person holds.
        created_at (datetime.datetime):
        revoked (bool): Revoked: it works no more.
        expired (bool): Past its expiry: it works no more.
        version (int): When Clerk last changed it, in milliseconds since the epoch: it grows at
            each change, so that a client hearing of changes (live updates) ignores
            one older than what it read. Never an `ETag`: the last write wins
            (docs/adr/0001).
        secret (str): What the key's holder exchanges with the STS. This API never shows it
            again: keep it now, or revoke the key and create another.
        created_by (str | Unset): A person's ID: Clerk's user ID.
        expires_at (datetime.datetime | Unset): When it stops working.
        last_used_at (datetime.datetime | Unset): When it was last exchanged, if ever.
    """

    id: str
    name: str
    scopes: list[str]
    created_at: datetime.datetime
    revoked: bool
    expired: bool
    version: int
    secret: str
    created_by: str | Unset = UNSET
    expires_at: datetime.datetime | Unset = UNSET
    last_used_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        scopes = self.scopes

        created_at = self.created_at.isoformat()

        revoked = self.revoked

        expired = self.expired

        version = self.version

        secret = self.secret

        created_by = self.created_by

        expires_at: str | Unset = UNSET
        if not isinstance(self.expires_at, Unset):
            expires_at = self.expires_at.isoformat()

        last_used_at: str | Unset = UNSET
        if not isinstance(self.last_used_at, Unset):
            last_used_at = self.last_used_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "scopes": scopes,
                "createdAt": created_at,
                "revoked": revoked,
                "expired": expired,
                "version": version,
                "secret": secret,
            }
        )
        if created_by is not UNSET:
            field_dict["createdBy"] = created_by
        if expires_at is not UNSET:
            field_dict["expiresAt"] = expires_at
        if last_used_at is not UNSET:
            field_dict["lastUsedAt"] = last_used_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        scopes = cast(list[str], d.pop("scopes"))

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        revoked = d.pop("revoked")

        expired = d.pop("expired")

        version = d.pop("version")

        secret = d.pop("secret")

        created_by = d.pop("createdBy", UNSET)

        _expires_at = d.pop("expiresAt", UNSET)
        expires_at: datetime.datetime | Unset
        if isinstance(_expires_at, Unset):
            expires_at = UNSET
        else:
            expires_at = datetime.datetime.fromisoformat(_expires_at)

        _last_used_at = d.pop("lastUsedAt", UNSET)
        last_used_at: datetime.datetime | Unset
        if isinstance(_last_used_at, Unset):
            last_used_at = UNSET
        else:
            last_used_at = datetime.datetime.fromisoformat(_last_used_at)

        created_api_key = cls(
            id=id,
            name=name,
            scopes=scopes,
            created_at=created_at,
            revoked=revoked,
            expired=expired,
            version=version,
            secret=secret,
            created_by=created_by,
            expires_at=expires_at,
            last_used_at=last_used_at,
        )

        created_api_key.additional_properties = d
        return created_api_key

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
