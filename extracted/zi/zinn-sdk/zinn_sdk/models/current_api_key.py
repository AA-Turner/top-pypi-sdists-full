from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CurrentApiKey")


@_attrs_define
class CurrentApiKey:
    """The calling API key, described by itself (`getCurrentApiKey`): the `ApiKey` metadata plus the organization the key
    belongs to. The secret and its hash are **never** returned.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str):  Example: CI deploy key.
            prefix (str): The key's public lookup id (the middle segment of the token). Example: EXAMPLEPREFIX00.
            scopes (list[str]): The RBAC permission keys this key may exercise. Example: ['sites.view', 'sites.create'].
            sandbox (bool): A sandbox (test-mode) key suppresses billing + provisioning. Example: False.
            created_at (datetime.datetime):
            org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            last_used_at (datetime.datetime | None | Unset): When the key last authenticated a request, to within five
                minutes (the stamp is refreshed at most once per five minutes); null if never used.
            revoked_at (datetime.datetime | None | Unset): Always null on a listed/fetched key — revoked keys are not
                returned.
    """

    id: UUID
    name: str
    prefix: str
    scopes: list[str]
    sandbox: bool
    created_at: datetime.datetime
    org_id: UUID
    last_used_at: datetime.datetime | None | Unset = UNSET
    revoked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        prefix = self.prefix

        scopes = self.scopes

        sandbox = self.sandbox

        created_at = self.created_at.isoformat()

        org_id = str(self.org_id)

        last_used_at: None | str | Unset
        if isinstance(self.last_used_at, Unset):
            last_used_at = UNSET
        elif isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        revoked_at: None | str | Unset
        if isinstance(self.revoked_at, Unset):
            revoked_at = UNSET
        elif isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "prefix": prefix,
                "scopes": scopes,
                "sandbox": sandbox,
                "created_at": created_at,
                "org_id": org_id,
            }
        )
        if last_used_at is not UNSET:
            field_dict["last_used_at"] = last_used_at
        if revoked_at is not UNSET:
            field_dict["revoked_at"] = revoked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        prefix = d.pop("prefix")

        scopes = cast(list[str], d.pop("scopes"))

        sandbox = d.pop("sandbox")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        org_id = UUID(d.pop("org_id"))

        def _parse_last_used_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at", UNSET))

        def _parse_revoked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at", UNSET))

        current_api_key = cls(
            id=id,
            name=name,
            prefix=prefix,
            scopes=scopes,
            sandbox=sandbox,
            created_at=created_at,
            org_id=org_id,
            last_used_at=last_used_at,
            revoked_at=revoked_at,
        )

        current_api_key.additional_properties = d
        return current_api_key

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
