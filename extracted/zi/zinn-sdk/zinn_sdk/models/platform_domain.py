from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="PlatformDomain")


@_attrs_define
class PlatformDomain:
    """A domain the platform owns for itself. Distinct from a customer's domain: it has no order line, no site and no
    invoice — its cost is a supplier cost like any other piece of infrastructure.

        Attributes:
            id (UUID):
            fqdn (str):  Example: zinnpreview.com.
            status (str): The domain lifecycle state — `pending_registration` through `active`. Example: active.
            registrar_driver (str): Which registrar adapter holds it. Blank for a domain we did not register. Example:
                openprovider.
            registered_at (str): ISO-8601, or blank while the registration has not completed.
            expires_at (str): ISO-8601, or blank while unknown. What the renewal scheduler acts on.
            auto_renew (bool):
            registrar_lock (bool): `clientTransferProhibited` at the registry.
            privacy_enabled (bool):
            nameservers (list[str]): Where the domain currently delegates. Empty means *not delegated yet* — a real state,
                not a missing value: the authority is provider-assigned and the pair is set once the zone exists.
            is_preview_domain (bool): True for the domain `PREVIEW_URL_DOMAIN` currently names — the one every customer's
                preview URL depends on, whose expiry is not a routine renewal.
            dns_managed_externally (bool): True when the zone's records belong to an app outside this platform. The holder
                page never writes there (and strips what it wrote, records and mirror claims), and the holder edge never issues
                a certificate for it (docs/845 §9).
    """

    id: UUID
    fqdn: str
    status: str
    registrar_driver: str
    registered_at: str
    expires_at: str
    auto_renew: bool
    registrar_lock: bool
    privacy_enabled: bool
    nameservers: list[str]
    is_preview_domain: bool
    dns_managed_externally: bool

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        fqdn = self.fqdn

        status = self.status

        registrar_driver = self.registrar_driver

        registered_at = self.registered_at

        expires_at = self.expires_at

        auto_renew = self.auto_renew

        registrar_lock = self.registrar_lock

        privacy_enabled = self.privacy_enabled

        nameservers = self.nameservers

        is_preview_domain = self.is_preview_domain

        dns_managed_externally = self.dns_managed_externally

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "fqdn": fqdn,
                "status": status,
                "registrar_driver": registrar_driver,
                "registered_at": registered_at,
                "expires_at": expires_at,
                "auto_renew": auto_renew,
                "registrar_lock": registrar_lock,
                "privacy_enabled": privacy_enabled,
                "nameservers": nameservers,
                "is_preview_domain": is_preview_domain,
                "dns_managed_externally": dns_managed_externally,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        fqdn = d.pop("fqdn")

        status = d.pop("status")

        registrar_driver = d.pop("registrar_driver")

        registered_at = d.pop("registered_at")

        expires_at = d.pop("expires_at")

        auto_renew = d.pop("auto_renew")

        registrar_lock = d.pop("registrar_lock")

        privacy_enabled = d.pop("privacy_enabled")

        nameservers = cast(list[str], d.pop("nameservers"))

        is_preview_domain = d.pop("is_preview_domain")

        dns_managed_externally = d.pop("dns_managed_externally")

        platform_domain = cls(
            id=id,
            fqdn=fqdn,
            status=status,
            registrar_driver=registrar_driver,
            registered_at=registered_at,
            expires_at=expires_at,
            auto_renew=auto_renew,
            registrar_lock=registrar_lock,
            privacy_enabled=privacy_enabled,
            nameservers=nameservers,
            is_preview_domain=is_preview_domain,
            dns_managed_externally=dns_managed_externally,
        )

        return platform_domain
