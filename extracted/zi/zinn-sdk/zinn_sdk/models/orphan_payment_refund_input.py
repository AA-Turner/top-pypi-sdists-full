from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OrphanPaymentRefundInput")


@_attrs_define
class OrphanPaymentRefundInput:
    """
    Attributes:
        note (str | Unset):  Default: ''.
        cancel_subscription (bool | Unset):  Default: True.
    """

    note: str | Unset = ""
    cancel_subscription: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        note = self.note

        cancel_subscription = self.cancel_subscription

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if note is not UNSET:
            field_dict["note"] = note
        if cancel_subscription is not UNSET:
            field_dict["cancel_subscription"] = cancel_subscription

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        note = d.pop("note", UNSET)

        cancel_subscription = d.pop("cancel_subscription", UNSET)

        orphan_payment_refund_input = cls(
            note=note,
            cancel_subscription=cancel_subscription,
        )

        orphan_payment_refund_input.additional_properties = d
        return orphan_payment_refund_input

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
