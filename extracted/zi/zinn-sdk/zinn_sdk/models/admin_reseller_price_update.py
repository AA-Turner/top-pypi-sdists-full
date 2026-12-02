from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminResellerPriceUpdate")


@_attrs_define
class AdminResellerPriceUpdate:
    """
    Attributes:
        amount_minor (int | Unset):
        is_active (bool | Unset):
    """

    amount_minor: int | Unset = UNSET
    is_active: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        is_active = self.is_active

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if is_active is not UNSET:
            field_dict["is_active"] = is_active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor", UNSET)

        is_active = d.pop("is_active", UNSET)

        admin_reseller_price_update = cls(
            amount_minor=amount_minor,
            is_active=is_active,
        )

        return admin_reseller_price_update
