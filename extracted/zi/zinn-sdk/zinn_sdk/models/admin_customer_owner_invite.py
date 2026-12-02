from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminCustomerOwnerInvite")


@_attrs_define
class AdminCustomerOwnerInvite:
    """
    Attributes:
        email (str):
        reason (str):
    """

    email: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        reason = d.pop("reason")

        admin_customer_owner_invite = cls(
            email=email,
            reason=reason,
        )

        return admin_customer_owner_invite
