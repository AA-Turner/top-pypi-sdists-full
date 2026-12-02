from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.abuse_sender_write_kind import AbuseSenderWriteKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AbuseSenderWrite")


@_attrs_define
class AbuseSenderWrite:
    """Create or update a recognised sender. All fields optional on PATCH.

    Attributes:
        pattern (str | Unset):
        provider (str | Unset):
        active (bool | Unset):
        kind (AbuseSenderWriteKind | Unset):
        default_category (str | Unset):
        reply_address (str | Unset):
        manual_reply_step (str | Unset):
        note (str | Unset):
    """

    pattern: str | Unset = UNSET
    provider: str | Unset = UNSET
    active: bool | Unset = UNSET
    kind: AbuseSenderWriteKind | Unset = UNSET
    default_category: str | Unset = UNSET
    reply_address: str | Unset = UNSET
    manual_reply_step: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pattern = self.pattern

        provider = self.provider

        active = self.active

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        default_category = self.default_category

        reply_address = self.reply_address

        manual_reply_step = self.manual_reply_step

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if pattern is not UNSET:
            field_dict["pattern"] = pattern
        if provider is not UNSET:
            field_dict["provider"] = provider
        if active is not UNSET:
            field_dict["active"] = active
        if kind is not UNSET:
            field_dict["kind"] = kind
        if default_category is not UNSET:
            field_dict["default_category"] = default_category
        if reply_address is not UNSET:
            field_dict["reply_address"] = reply_address
        if manual_reply_step is not UNSET:
            field_dict["manual_reply_step"] = manual_reply_step
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pattern = d.pop("pattern", UNSET)

        provider = d.pop("provider", UNSET)

        active = d.pop("active", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: AbuseSenderWriteKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AbuseSenderWriteKind(_kind)

        default_category = d.pop("default_category", UNSET)

        reply_address = d.pop("reply_address", UNSET)

        manual_reply_step = d.pop("manual_reply_step", UNSET)

        note = d.pop("note", UNSET)

        abuse_sender_write = cls(
            pattern=pattern,
            provider=provider,
            active=active,
            kind=kind,
            default_category=default_category,
            reply_address=reply_address,
            manual_reply_step=manual_reply_step,
            note=note,
        )

        abuse_sender_write.additional_properties = d
        return abuse_sender_write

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
