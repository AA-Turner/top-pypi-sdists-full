from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RegisterPlatformDomainRequest")


@_attrs_define
class RegisterPlatformDomainRequest:
    """
    Attributes:
        fqdn (str): The fully-qualified domain to register, e.g. `zinnpreview.com`.
        years (int | Unset): Registration term. Default: 1.
        dns_managed_externally (bool | Unset): Register a domain whose DNS an external app will serve: no holder page
            records are ever written to its zone (docs/845 §9). Default: False.
        origin_only (bool | Unset): Register the neutral origin-only domain for hostname-only CDNs (docs/19). It is
            created with `dns_managed_externally` set in the same insert, so no holder page, included mail or public
            certificate is ever published on it (D42752). The configured origin domain is always sealed this way. Default:
            False.
    """

    fqdn: str
    years: int | Unset = 1
    dns_managed_externally: bool | Unset = False
    origin_only: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        years = self.years

        dns_managed_externally = self.dns_managed_externally

        origin_only = self.origin_only

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if years is not UNSET:
            field_dict["years"] = years
        if dns_managed_externally is not UNSET:
            field_dict["dns_managed_externally"] = dns_managed_externally
        if origin_only is not UNSET:
            field_dict["origin_only"] = origin_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        years = d.pop("years", UNSET)

        dns_managed_externally = d.pop("dns_managed_externally", UNSET)

        origin_only = d.pop("origin_only", UNSET)

        register_platform_domain_request = cls(
            fqdn=fqdn,
            years=years,
            dns_managed_externally=dns_managed_externally,
            origin_only=origin_only,
        )

        return register_platform_domain_request
