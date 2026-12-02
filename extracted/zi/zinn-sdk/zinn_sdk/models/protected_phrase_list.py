from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.protected_phrase import ProtectedPhrase


T = TypeVar("T", bound="ProtectedPhraseList")


@_attrs_define
class ProtectedPhraseList:
    """
    Attributes:
        phrases (list[ProtectedPhrase]):
    """

    phrases: list[ProtectedPhrase]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrases = []
        for phrases_item_data in self.phrases:
            phrases_item = phrases_item_data.to_dict()
            phrases.append(phrases_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrases": phrases,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.protected_phrase import ProtectedPhrase  # noqa: PLC0415

        d = dict(src_dict)
        phrases = []
        _phrases = d.pop("phrases")
        for phrases_item_data in _phrases:
            phrases_item = ProtectedPhrase.from_dict(phrases_item_data)

            phrases.append(phrases_item)

        protected_phrase_list = cls(
            phrases=phrases,
        )

        protected_phrase_list.additional_properties = d
        return protected_phrase_list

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
