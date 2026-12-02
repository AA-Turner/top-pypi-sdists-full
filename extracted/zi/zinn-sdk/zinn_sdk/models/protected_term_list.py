from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.protected_term import ProtectedTerm


T = TypeVar("T", bound="ProtectedTermList")


@_attrs_define
class ProtectedTermList:
    """
    Attributes:
        terms (list[ProtectedTerm]): The whole glossary, sorted alphabetically (case-insensitively). Deliberately
            **not** cursor-paginated: it is a bounded, self-owned reference list read as one unit by one screen, and an
            operator wants it in alphabetical order rather than newest-first. A glossary over 1000 entries is a `422` naming
            the cap, never a silent truncation that would leave terms unprotected with no sign.
    """

    terms: list[ProtectedTerm]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        terms = []
        for terms_item_data in self.terms:
            terms_item = terms_item_data.to_dict()
            terms.append(terms_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "terms": terms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.protected_term import ProtectedTerm  # noqa: PLC0415

        d = dict(src_dict)
        terms = []
        _terms = d.pop("terms")
        for terms_item_data in _terms:
            terms_item = ProtectedTerm.from_dict(terms_item_data)

            terms.append(terms_item)

        protected_term_list = cls(
            terms=terms,
        )

        protected_term_list.additional_properties = d
        return protected_term_list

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
