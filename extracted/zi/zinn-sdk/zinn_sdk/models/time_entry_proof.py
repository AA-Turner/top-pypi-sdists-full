from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_entry_proof_kind import TimeEntryProofKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeEntryProof")


@_attrs_define
class TimeEntryProof:
    """
    Attributes:
        id (UUID):
        entry_id (UUID):
        kind (TimeEntryProofKind):
        url (str):
        note (str):
        created_at (datetime.datetime):
        added_by_id (None | Unset | UUID):
    """

    id: UUID
    entry_id: UUID
    kind: TimeEntryProofKind
    url: str
    note: str
    created_at: datetime.datetime
    added_by_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        entry_id = str(self.entry_id)

        kind = self.kind.value

        url = self.url

        note = self.note

        created_at = self.created_at.isoformat()

        added_by_id: None | str | Unset
        if isinstance(self.added_by_id, Unset):
            added_by_id = UNSET
        elif isinstance(self.added_by_id, UUID):
            added_by_id = str(self.added_by_id)
        else:
            added_by_id = self.added_by_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "entry_id": entry_id,
                "kind": kind,
                "url": url,
                "note": note,
                "created_at": created_at,
            }
        )
        if added_by_id is not UNSET:
            field_dict["added_by_id"] = added_by_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        entry_id = UUID(d.pop("entry_id"))

        kind = TimeEntryProofKind(d.pop("kind"))

        url = d.pop("url")

        note = d.pop("note")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_added_by_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                added_by_id_type_0 = UUID(data)

                return added_by_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        added_by_id = _parse_added_by_id(d.pop("added_by_id", UNSET))

        time_entry_proof = cls(
            id=id,
            entry_id=entry_id,
            kind=kind,
            url=url,
            note=note,
            created_at=created_at,
            added_by_id=added_by_id,
        )

        return time_entry_proof
