from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ticket_plugin_credentials_item_kind import AdminTicketPluginCredentialsItemKind

T = TypeVar("T", bound="AdminTicketPluginCredentialsItem")


@_attrs_define
class AdminTicketPluginCredentialsItem:
    """
    Attributes:
        id (UUID):
        kind (AdminTicketPluginCredentialsItemKind):
        url (str):
        username (str):
        notes (str):
        secret_masked (None | str): A fixed mask while the secret exists; `null` once purged.
        expires_at (datetime.datetime | None):
        created_at (datetime.datetime):
        purged_at (datetime.datetime | None):
        last_revealed_at (datetime.datetime | None):
    """

    id: UUID
    kind: AdminTicketPluginCredentialsItemKind
    url: str
    username: str
    notes: str
    secret_masked: None | str
    expires_at: datetime.datetime | None
    created_at: datetime.datetime
    purged_at: datetime.datetime | None
    last_revealed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        url = self.url

        username = self.username

        notes = self.notes

        secret_masked: None | str
        secret_masked = self.secret_masked

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        created_at = self.created_at.isoformat()

        purged_at: None | str
        if isinstance(self.purged_at, datetime.datetime):
            purged_at = self.purged_at.isoformat()
        else:
            purged_at = self.purged_at

        last_revealed_at: None | str
        if isinstance(self.last_revealed_at, datetime.datetime):
            last_revealed_at = self.last_revealed_at.isoformat()
        else:
            last_revealed_at = self.last_revealed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "url": url,
                "username": username,
                "notes": notes,
                "secret_masked": secret_masked,
                "expires_at": expires_at,
                "created_at": created_at,
                "purged_at": purged_at,
                "last_revealed_at": last_revealed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AdminTicketPluginCredentialsItemKind(d.pop("kind"))

        url = d.pop("url")

        username = d.pop("username")

        notes = d.pop("notes")

        def _parse_secret_masked(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        secret_masked = _parse_secret_masked(d.pop("secret_masked"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_purged_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purged_at_type_0 = datetime.datetime.fromisoformat(data)

                return purged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        purged_at = _parse_purged_at(d.pop("purged_at"))

        def _parse_last_revealed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_revealed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_revealed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_revealed_at = _parse_last_revealed_at(d.pop("last_revealed_at"))

        admin_ticket_plugin_credentials_item = cls(
            id=id,
            kind=kind,
            url=url,
            username=username,
            notes=notes,
            secret_masked=secret_masked,
            expires_at=expires_at,
            created_at=created_at,
            purged_at=purged_at,
            last_revealed_at=last_revealed_at,
        )

        admin_ticket_plugin_credentials_item.additional_properties = d
        return admin_ticket_plugin_credentials_item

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
