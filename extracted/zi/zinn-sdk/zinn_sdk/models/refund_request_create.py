from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RefundRequestCreate")


@_attrs_define
class RefundRequestCreate:
    """Optional body for opening a refund request — the amount is server-decided.

    Attributes:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason (str | Unset):
        to_wallet (bool | Unset): Ignored. Refunds are issued as Zinn® credit to the account wallet (owner ruling
            2026-10-26); the field is accepted so older clients are not refused. ⛔ No schema `default` (a defaulted property
            becomes REQUIRED in the generated TypeScript).
    """

    org_id: UUID | Unset = UNSET
    reason: str | Unset = UNSET
    to_wallet: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        reason = self.reason

        to_wallet = self.to_wallet

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if reason is not UNSET:
            field_dict["reason"] = reason
        if to_wallet is not UNSET:
            field_dict["to_wallet"] = to_wallet

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        reason = d.pop("reason", UNSET)

        to_wallet = d.pop("to_wallet", UNSET)

        refund_request_create = cls(
            org_id=org_id,
            reason=reason,
            to_wallet=to_wallet,
        )

        refund_request_create.additional_properties = d
        return refund_request_create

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
