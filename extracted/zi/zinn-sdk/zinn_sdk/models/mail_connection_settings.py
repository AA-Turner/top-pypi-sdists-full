from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MailConnectionSettings")


@_attrs_define
class MailConnectionSettings:
    """The IMAP/SMTP endpoints for a mail client.

    Attributes:
        imap_host (str):
        imap_port (int):
        imap_ssl (bool):
        smtp_host (str):
        smtp_port (int):
        smtp_starttls (bool):
    """

    imap_host: str
    imap_port: int
    imap_ssl: bool
    smtp_host: str
    smtp_port: int
    smtp_starttls: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        imap_host = self.imap_host

        imap_port = self.imap_port

        imap_ssl = self.imap_ssl

        smtp_host = self.smtp_host

        smtp_port = self.smtp_port

        smtp_starttls = self.smtp_starttls

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "imap_host": imap_host,
                "imap_port": imap_port,
                "imap_ssl": imap_ssl,
                "smtp_host": smtp_host,
                "smtp_port": smtp_port,
                "smtp_starttls": smtp_starttls,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        imap_host = d.pop("imap_host")

        imap_port = d.pop("imap_port")

        imap_ssl = d.pop("imap_ssl")

        smtp_host = d.pop("smtp_host")

        smtp_port = d.pop("smtp_port")

        smtp_starttls = d.pop("smtp_starttls")

        mail_connection_settings = cls(
            imap_host=imap_host,
            imap_port=imap_port,
            imap_ssl=imap_ssl,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_starttls=smtp_starttls,
        )

        mail_connection_settings.additional_properties = d
        return mail_connection_settings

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
