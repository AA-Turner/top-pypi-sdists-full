from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="UpdatePlatformDomainRequest")


@_attrs_define
class UpdatePlatformDomainRequest:
    """
    Attributes:
        dns_managed_externally (bool): `true` releases the zone to an external app — the holder records and their mirror
            claims are stripped and never written again. `false` hands it back, and a domain with no site gets the holder
            page again.
    """

    dns_managed_externally: bool

    def to_dict(self) -> dict[str, Any]:
        dns_managed_externally = self.dns_managed_externally

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "dns_managed_externally": dns_managed_externally,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        dns_managed_externally = d.pop("dns_managed_externally")

        update_platform_domain_request = cls(
            dns_managed_externally=dns_managed_externally,
        )

        return update_platform_domain_request
