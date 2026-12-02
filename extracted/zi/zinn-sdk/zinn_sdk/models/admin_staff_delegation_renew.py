from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminStaffDelegationRenew")


@_attrs_define
class AdminStaffDelegationRenew:
    """
    Attributes:
        days (int | Unset):  Default: 30.
        reason (str | Unset):
    """

    days: int | Unset = 30
    reason: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if days is not UNSET:
            field_dict["days"] = days
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        days = d.pop("days", UNSET)

        reason = d.pop("reason", UNSET)

        admin_staff_delegation_renew = cls(
            days=days,
            reason=reason,
        )

        return admin_staff_delegation_renew
