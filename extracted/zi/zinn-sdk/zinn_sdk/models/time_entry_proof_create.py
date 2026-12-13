from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.time_entry_proof_create_kind import TimeEntryProofCreateKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeEntryProofCreate")


@_attrs_define
class TimeEntryProofCreate:
    """
    Attributes:
        url (str): An https:// link. Anything else is refused with 422.
        kind (TimeEntryProofCreateKind | Unset): Detected from the link when omitted.
        note (str | Unset):
    """

    url: str
    kind: TimeEntryProofCreateKind | Unset = UNSET
    note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        _kind = d.pop("kind", UNSET)
        kind: TimeEntryProofCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = TimeEntryProofCreateKind(_kind)

        note = d.pop("note", UNSET)

        time_entry_proof_create = cls(
            url=url,
            kind=kind,
            note=note,
        )

        return time_entry_proof_create
