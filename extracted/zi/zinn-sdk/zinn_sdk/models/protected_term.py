from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.protected_term_kind import ProtectedTermKind

T = TypeVar("T", bound="ProtectedTerm")


@_attrs_define
class ProtectedTerm:
    """One glossary entry.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        term (str):
        kind (ProtectedTermKind): What claim a glossary entry makes.

            `brand` — a proper noun with a canonical spelling (`Zinn Digital®`, `CloudLinux`, `WordPress`). It is named in
            the translation prompt and the result is **rejected** if the term did not survive it unchanged. Matched case-
            sensitively: a brand has one spelling (CLAUDE.md §2.15), and consistent entity data per locale is what §2.18
            asks for.

            `loanword` — a word or acronym that *may* legitimately read the same in the target (`Email`, `DNS`, `SEO`). It
            is **not** named in the prompt and nothing forces it to stay English; the model is free to translate it, and
            usually should. Its only effect is that a source which reduces entirely to loanwords is exempt from the byte-
            identical passthrough check. Matched case-insensitively.
        notes (str): Why this entry exists. Staff-facing only; never sent to the model.
        enabled (bool): A disabled term is ignored by the pipeline but keeps its note — the way to retire an entry
            without losing why it was added.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    term: str
    kind: ProtectedTermKind
    notes: str
    enabled: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        term = self.term

        kind = self.kind.value

        notes = self.notes

        enabled = self.enabled

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "term": term,
                "kind": kind,
                "notes": notes,
                "enabled": enabled,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        term = d.pop("term")

        kind = ProtectedTermKind(d.pop("kind"))

        notes = d.pop("notes")

        enabled = d.pop("enabled")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        protected_term = cls(
            id=id,
            term=term,
            kind=kind,
            notes=notes,
            enabled=enabled,
            created_at=created_at,
            updated_at=updated_at,
        )

        protected_term.additional_properties = d
        return protected_term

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
