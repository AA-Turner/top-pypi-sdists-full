from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.protected_term_kind import ProtectedTermKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProtectedTermWrite")


@_attrs_define
class ProtectedTermWrite:
    """Create or update body. On `POST`, `term` is required and the others default. On `PATCH` every field is optional and
    only the ones sent are changed.

        Attributes:
            term (str): One term, not a list. Internal whitespace is collapsed; a newline is a `422`, because a pasted list
                would otherwise become a single entry matching nothing.
            kind (ProtectedTermKind | Unset): What claim a glossary entry makes.

                `brand` — a proper noun with a canonical spelling (`Zinn Digital®`, `CloudLinux`, `WordPress`). It is named in
                the translation prompt and the result is **rejected** if the term did not survive it unchanged. Matched case-
                sensitively: a brand has one spelling (CLAUDE.md §2.15), and consistent entity data per locale is what §2.18
                asks for.

                `loanword` — a word or acronym that *may* legitimately read the same in the target (`Email`, `DNS`, `SEO`). It
                is **not** named in the prompt and nothing forces it to stay English; the model is free to translate it, and
                usually should. Its only effect is that a source which reduces entirely to loanwords is exempt from the byte-
                identical passthrough check. Matched case-insensitively.
            notes (str | Unset):
            enabled (bool | Unset):
    """

    term: str
    kind: ProtectedTermKind | Unset = UNSET
    notes: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        notes = self.notes

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term": term,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if notes is not UNSET:
            field_dict["notes"] = notes
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term = d.pop("term")

        _kind = d.pop("kind", UNSET)
        kind: ProtectedTermKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = ProtectedTermKind(_kind)

        notes = d.pop("notes", UNSET)

        enabled = d.pop("enabled", UNSET)

        protected_term_write = cls(
            term=term,
            kind=kind,
            notes=notes,
            enabled=enabled,
        )

        protected_term_write.additional_properties = d
        return protected_term_write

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
