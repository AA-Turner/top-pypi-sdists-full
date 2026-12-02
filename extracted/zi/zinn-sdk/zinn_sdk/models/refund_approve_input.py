from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RefundApproveInput")


@_attrs_define
class RefundApproveInput:
    """A staff approval. The refund is issued as Zinn® credit; `to_original_source` is the owner's audited override only.

    Attributes:
        note (str | Unset):
        to_original_source (bool | Unset): `true` sends this refund back to the original payment method — the owner
            only, with `override_reason`; anyone else is 403. Omitted means `false` (Zinn® credit).
        override_reason (str | Unset):
    """

    note: str | Unset = UNSET
    to_original_source: bool | Unset = UNSET
    override_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        note = self.note

        to_original_source = self.to_original_source

        override_reason = self.override_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if note is not UNSET:
            field_dict["note"] = note
        if to_original_source is not UNSET:
            field_dict["to_original_source"] = to_original_source
        if override_reason is not UNSET:
            field_dict["override_reason"] = override_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        note = d.pop("note", UNSET)

        to_original_source = d.pop("to_original_source", UNSET)

        override_reason = d.pop("override_reason", UNSET)

        refund_approve_input = cls(
            note=note,
            to_original_source=to_original_source,
            override_reason=override_reason,
        )

        refund_approve_input.additional_properties = d
        return refund_approve_input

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
