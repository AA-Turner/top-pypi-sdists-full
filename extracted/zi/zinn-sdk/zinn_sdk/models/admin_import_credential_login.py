from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminImportCredentialLogin")


@_attrs_define
class AdminImportCredentialLogin:
    """
    Attributes:
        username (str):
        imap_host (str):
        imap_port (int):
        jmap_url (str):
    """

    username: str
    imap_host: str
    imap_port: int
    jmap_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        username = self.username

        imap_host = self.imap_host

        imap_port = self.imap_port

        jmap_url = self.jmap_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "username": username,
                "imap_host": imap_host,
                "imap_port": imap_port,
                "jmap_url": jmap_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        username = d.pop("username")

        imap_host = d.pop("imap_host")

        imap_port = d.pop("imap_port")

        jmap_url = d.pop("jmap_url")

        admin_import_credential_login = cls(
            username=username,
            imap_host=imap_host,
            imap_port=imap_port,
            jmap_url=jmap_url,
        )

        admin_import_credential_login.additional_properties = d
        return admin_import_credential_login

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
