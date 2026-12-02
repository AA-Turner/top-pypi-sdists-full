from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_support_credential_input_kind import PluginSupportCredentialInputKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginSupportCredentialInput")


@_attrs_define
class PluginSupportCredentialInput:
    """
    Attributes:
        kind (PluginSupportCredentialInputKind):
        secret (str): Written to Vault, never to the database; never logged, never returned by a list or read; purged 30
            days after the ticket closes.
        url (str | Unset):
        username (str | Unset):
        notes (str | Unset):
        expires_at (datetime.datetime | None | Unset):
    """

    kind: PluginSupportCredentialInputKind
    secret: str
    url: str | Unset = UNSET
    username: str | Unset = UNSET
    notes: str | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        secret = self.secret

        url = self.url

        username = self.username

        notes = self.notes

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "secret": secret,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if username is not UNSET:
            field_dict["username"] = username
        if notes is not UNSET:
            field_dict["notes"] = notes
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = PluginSupportCredentialInputKind(d.pop("kind"))

        secret = d.pop("secret")

        url = d.pop("url", UNSET)

        username = d.pop("username", UNSET)

        notes = d.pop("notes", UNSET)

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

        plugin_support_credential_input = cls(
            kind=kind,
            secret=secret,
            url=url,
            username=username,
            notes=notes,
            expires_at=expires_at,
        )

        plugin_support_credential_input.additional_properties = d
        return plugin_support_credential_input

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
