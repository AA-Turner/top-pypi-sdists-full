from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DomainEmailRoutingAddressWrite")


@_attrs_define
class DomainEmailRoutingAddressWrite:
    """
    Attributes:
        email (str): **The provider emails this address a verification link.** It is a write that reaches a third party,
            so it is permissioned and audit-logged accordingly. Example: owner@example.com.
    """

    email: str

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        domain_email_routing_address_write = cls(
            email=email,
        )

        return domain_email_routing_address_write
