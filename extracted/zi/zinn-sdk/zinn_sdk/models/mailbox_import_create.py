from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mailbox_import_create_port import MailboxImportCreatePort
from ..types import UNSET, Unset

T = TypeVar("T", bound="MailboxImportCreate")


@_attrs_define
class MailboxImportCreate:
    """Body for `startMailboxImport`: how to sign in to the mailbox at the other provider. `password` is write-only and is
    never returned or stored outside our secret store.

        Attributes:
            host (str): The other provider's IMAP server, e.g. `imap.example.com`.
            username (str):
            password (str):
            port (MailboxImportCreatePort | Unset): `0` tries 993 (TLS) then 143. Default: MailboxImportCreatePort.VALUE_0.
    """

    host: str
    username: str
    password: str
    port: MailboxImportCreatePort | Unset = MailboxImportCreatePort.VALUE_0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        username = self.username

        password = self.password

        port: int | Unset = UNSET
        if not isinstance(self.port, Unset):
            port = self.port.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "username": username,
                "password": password,
            }
        )
        if port is not UNSET:
            field_dict["port"] = port

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        username = d.pop("username")

        password = d.pop("password")

        _port = d.pop("port", UNSET)
        port: MailboxImportCreatePort | Unset
        if isinstance(_port, Unset):
            port = UNSET
        else:
            port = MailboxImportCreatePort(_port)

        mailbox_import_create = cls(
            host=host,
            username=username,
            password=password,
            port=port,
        )

        mailbox_import_create.additional_properties = d
        return mailbox_import_create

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
