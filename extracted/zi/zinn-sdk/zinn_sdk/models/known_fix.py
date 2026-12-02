from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.known_fix_kind import KnownFixKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="KnownFix")


@_attrs_define
class KnownFix:
    """
    Attributes:
        signature_hash (str):
        signature (str):
        kind (KnownFixKind):
        fixed_at (datetime.datetime):
        source (str | Unset):
        note (str | Unset):
    """

    signature_hash: str
    signature: str
    kind: KnownFixKind
    fixed_at: datetime.datetime
    source: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signature_hash = self.signature_hash

        signature = self.signature

        kind = self.kind.value

        fixed_at = self.fixed_at.isoformat()

        source = self.source

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "signature_hash": signature_hash,
                "signature": signature,
                "kind": kind,
                "fixed_at": fixed_at,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signature_hash = d.pop("signature_hash")

        signature = d.pop("signature")

        kind = KnownFixKind(d.pop("kind"))

        fixed_at = datetime.datetime.fromisoformat(d.pop("fixed_at"))

        source = d.pop("source", UNSET)

        note = d.pop("note", UNSET)

        known_fix = cls(
            signature_hash=signature_hash,
            signature=signature,
            kind=kind,
            fixed_at=fixed_at,
            source=source,
            note=note,
        )

        known_fix.additional_properties = d
        return known_fix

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
