from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerServiceHold")


@_attrs_define
class ResellerServiceHold:
    """
    Attributes:
        reason (str | Unset): Your own note for the audit trail — typically the invoice number that went unpaid.
            Recorded against the suspension; never shown to the client.
    """

    reason: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason", UNSET)

        reseller_service_hold = cls(
            reason=reason,
        )

        return reseller_service_hold
