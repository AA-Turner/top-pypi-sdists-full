from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_mailbox_create_imap_port import EmailMarketingColdMailboxCreateImapPort
from ..models.email_marketing_cold_mailbox_create_provider import EmailMarketingColdMailboxCreateProvider
from ..models.email_marketing_cold_mailbox_create_smtp_port import EmailMarketingColdMailboxCreateSmtpPort
from ..models.email_marketing_cold_mailbox_create_smtp_tls import EmailMarketingColdMailboxCreateSmtpTls
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdMailboxCreate")


@_attrs_define
class EmailMarketingColdMailboxCreate:
    """
    Attributes:
        email (str):
        smtp_host (str):
        imap_host (str):
        password (str):
        provider (EmailMarketingColdMailboxCreateProvider | Unset): The `sender-providers` mailbox row the servers came
            from (its DKIM selectors and SPF include decide the DNS records the mailbox is told to publish), or `imap_smtp`
            for any other mailbox. Only providers that accept a password or an app password over SMTP and IMAP: Microsoft
            365 and Outlook.com take only Microsoft sign-in and cannot connect. Default:
            EmailMarketingColdMailboxCreateProvider.IMAP_SMTP.
        display_name (str | Unset):
        smtp_port (EmailMarketingColdMailboxCreateSmtpPort | Unset):  Default:
            EmailMarketingColdMailboxCreateSmtpPort.VALUE_587.
        smtp_tls (EmailMarketingColdMailboxCreateSmtpTls | Unset):
        imap_port (EmailMarketingColdMailboxCreateImapPort | Unset):  Default:
            EmailMarketingColdMailboxCreateImapPort.VALUE_993.
        username (str | Unset): Defaults to `email`.
    """

    email: str
    smtp_host: str
    imap_host: str
    password: str
    provider: EmailMarketingColdMailboxCreateProvider | Unset = EmailMarketingColdMailboxCreateProvider.IMAP_SMTP
    display_name: str | Unset = UNSET
    smtp_port: EmailMarketingColdMailboxCreateSmtpPort | Unset = EmailMarketingColdMailboxCreateSmtpPort.VALUE_587
    smtp_tls: EmailMarketingColdMailboxCreateSmtpTls | Unset = UNSET
    imap_port: EmailMarketingColdMailboxCreateImapPort | Unset = EmailMarketingColdMailboxCreateImapPort.VALUE_993
    username: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        smtp_host = self.smtp_host

        imap_host = self.imap_host

        password = self.password

        provider: str | Unset = UNSET
        if not isinstance(self.provider, Unset):
            provider = self.provider.value

        display_name = self.display_name

        smtp_port: int | Unset = UNSET
        if not isinstance(self.smtp_port, Unset):
            smtp_port = self.smtp_port.value

        smtp_tls: str | Unset = UNSET
        if not isinstance(self.smtp_tls, Unset):
            smtp_tls = self.smtp_tls.value

        imap_port: int | Unset = UNSET
        if not isinstance(self.imap_port, Unset):
            imap_port = self.imap_port.value

        username = self.username

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "smtp_host": smtp_host,
                "imap_host": imap_host,
                "password": password,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if smtp_port is not UNSET:
            field_dict["smtp_port"] = smtp_port
        if smtp_tls is not UNSET:
            field_dict["smtp_tls"] = smtp_tls
        if imap_port is not UNSET:
            field_dict["imap_port"] = imap_port
        if username is not UNSET:
            field_dict["username"] = username

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        smtp_host = d.pop("smtp_host")

        imap_host = d.pop("imap_host")

        password = d.pop("password")

        _provider = d.pop("provider", UNSET)
        provider: EmailMarketingColdMailboxCreateProvider | Unset
        if isinstance(_provider, Unset):
            provider = UNSET
        else:
            provider = EmailMarketingColdMailboxCreateProvider(_provider)

        display_name = d.pop("display_name", UNSET)

        _smtp_port = d.pop("smtp_port", UNSET)
        smtp_port: EmailMarketingColdMailboxCreateSmtpPort | Unset
        if isinstance(_smtp_port, Unset):
            smtp_port = UNSET
        else:
            smtp_port = EmailMarketingColdMailboxCreateSmtpPort(_smtp_port)

        _smtp_tls = d.pop("smtp_tls", UNSET)
        smtp_tls: EmailMarketingColdMailboxCreateSmtpTls | Unset
        if isinstance(_smtp_tls, Unset):
            smtp_tls = UNSET
        else:
            smtp_tls = EmailMarketingColdMailboxCreateSmtpTls(_smtp_tls)

        _imap_port = d.pop("imap_port", UNSET)
        imap_port: EmailMarketingColdMailboxCreateImapPort | Unset
        if isinstance(_imap_port, Unset):
            imap_port = UNSET
        else:
            imap_port = EmailMarketingColdMailboxCreateImapPort(_imap_port)

        username = d.pop("username", UNSET)

        email_marketing_cold_mailbox_create = cls(
            email=email,
            smtp_host=smtp_host,
            imap_host=imap_host,
            password=password,
            provider=provider,
            display_name=display_name,
            smtp_port=smtp_port,
            smtp_tls=smtp_tls,
            imap_port=imap_port,
            username=username,
        )

        email_marketing_cold_mailbox_create.additional_properties = d
        return email_marketing_cold_mailbox_create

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
