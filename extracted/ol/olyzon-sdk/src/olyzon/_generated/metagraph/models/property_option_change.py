from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PropertyOptionChange")


@_attrs_define
class PropertyOptionChange:
    """An option in a select's new list: a known key to keep, relabel or archive; none to add.

    Attributes:
        label (str): An option's label: at least one non-blank character, stored trimmed.
        key (str | Unset):
        archived (bool | Unset):  Default: False.
    """

    label: str
    key: str | Unset = UNSET
    archived: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        key = self.key

        archived = self.archived

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
            }
        )
        if key is not UNSET:
            field_dict["key"] = key
        if archived is not UNSET:
            field_dict["archived"] = archived

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        key = d.pop("key", UNSET)

        archived = d.pop("archived", UNSET)

        property_option_change = cls(
            label=label,
            key=key,
            archived=archived,
        )

        property_option_change.additional_properties = d
        return property_option_change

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
