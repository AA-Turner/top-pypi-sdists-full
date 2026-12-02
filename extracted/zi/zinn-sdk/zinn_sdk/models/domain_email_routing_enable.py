from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainEmailRoutingEnable")


@_attrs_define
class DomainEmailRoutingEnable:
    """
    Attributes:
        confirm_domain (str | Unset): The domain's own name, typed. Required only when `impact.safe` is `false`. A
            string rather than a boolean deliberately: a boolean would be settable by a client that never showed the
            customer what they were about to lose. Example: example.com.
    """

    confirm_domain: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        confirm_domain = self.confirm_domain

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if confirm_domain is not UNSET:
            field_dict["confirm_domain"] = confirm_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm_domain = d.pop("confirm_domain", UNSET)

        domain_email_routing_enable = cls(
            confirm_domain=confirm_domain,
        )

        return domain_email_routing_enable
