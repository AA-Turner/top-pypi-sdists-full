from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_provider import MailProvider
from ..models.mailbox_client_setup_auth import MailboxClientSetupAuth

if TYPE_CHECKING:
    from ..models.mail_client_server import MailClientServer


T = TypeVar("T", bound="MailboxClientSetup")


@_attrs_define
class MailboxClientSetup:
    """Everything needed to add one mailbox to a mail app.

    Attributes:
        address (str): The mailbox address.
        domain (str):
        provider (MailProvider): Which provider serves a domain's mail. `custom` is **the reseller's own provider**
            (W40-MAIL, owner ruling 2026-09-06): a white-label reseller sells mail they buy elsewhere, declares its MX / SPF
            / DKIM / autodiscover / client hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is
            defaulted for it.
        username (str): What to type in the username field — the **full address**, on both the incoming and the outgoing
            server.
        auth (MailboxClientSetupAuth): How the customer proves who they are. `password` means the mailbox's own
            password, sent inside the TLS session `security` establishes.
        incoming (MailClientServer): One server a mail client connects to.
        outgoing (MailClientServer): One server a mail client connects to.
        apple_profile_available (bool): Whether `/v1/mail/mailboxes/{mailboxId}/apple-profile` will serve a profile for
            this mailbox.
        autodiscover_available (bool): Whether Outlook and Thunderbird can configure themselves from the address alone
            for this domain.
    """

    address: str
    domain: str
    provider: MailProvider
    username: str
    auth: MailboxClientSetupAuth
    incoming: MailClientServer
    outgoing: MailClientServer
    apple_profile_available: bool
    autodiscover_available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        address = self.address

        domain = self.domain

        provider = self.provider.value

        username = self.username

        auth = self.auth.value

        incoming = self.incoming.to_dict()

        outgoing = self.outgoing.to_dict()

        apple_profile_available = self.apple_profile_available

        autodiscover_available = self.autodiscover_available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "address": address,
                "domain": domain,
                "provider": provider,
                "username": username,
                "auth": auth,
                "incoming": incoming,
                "outgoing": outgoing,
                "apple_profile_available": apple_profile_available,
                "autodiscover_available": autodiscover_available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_client_server import MailClientServer  # noqa: PLC0415

        d = dict(src_dict)
        address = d.pop("address")

        domain = d.pop("domain")

        provider = MailProvider(d.pop("provider"))

        username = d.pop("username")

        auth = MailboxClientSetupAuth(d.pop("auth"))

        incoming = MailClientServer.from_dict(d.pop("incoming"))

        outgoing = MailClientServer.from_dict(d.pop("outgoing"))

        apple_profile_available = d.pop("apple_profile_available")

        autodiscover_available = d.pop("autodiscover_available")

        mailbox_client_setup = cls(
            address=address,
            domain=domain,
            provider=provider,
            username=username,
            auth=auth,
            incoming=incoming,
            outgoing=outgoing,
            apple_profile_available=apple_profile_available,
            autodiscover_available=autodiscover_available,
        )

        mailbox_client_setup.additional_properties = d
        return mailbox_client_setup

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
