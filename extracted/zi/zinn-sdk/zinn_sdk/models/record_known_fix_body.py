from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.record_known_fix_body_kind import RecordKnownFixBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordKnownFixBody")


@_attrs_define
class RecordKnownFixBody:
    """
    Attributes:
        sig (str):
        kind (RecordKnownFixBodyKind):
        note (str | Unset):
        digest_id (UUID | Unset):
    """

    sig: str
    kind: RecordKnownFixBodyKind
    note: str | Unset = UNSET
    digest_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sig = self.sig

        kind = self.kind.value

        note = self.note

        digest_id: str | Unset = UNSET
        if not isinstance(self.digest_id, Unset):
            digest_id = str(self.digest_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sig": sig,
                "kind": kind,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if digest_id is not UNSET:
            field_dict["digest_id"] = digest_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sig = d.pop("sig")

        kind = RecordKnownFixBodyKind(d.pop("kind"))

        note = d.pop("note", UNSET)

        _digest_id = d.pop("digest_id", UNSET)
        digest_id: UUID | Unset
        if isinstance(_digest_id, Unset):
            digest_id = UNSET
        else:
            digest_id = UUID(_digest_id)

        record_known_fix_body = cls(
            sig=sig,
            kind=kind,
            note=note,
            digest_id=digest_id,
        )

        record_known_fix_body.additional_properties = d
        return record_known_fix_body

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
