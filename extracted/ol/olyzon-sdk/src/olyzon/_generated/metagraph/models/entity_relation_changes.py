from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EntityRelationChanges")


@_attrs_define
class EntityRelationChanges:
    """Changes to a workspace's relation: only the fields given change; `null`
    clears its description. Its verb, target and cardinality never change.

        Attributes:
            inverse (str | Unset): A workspace's relation's verb, or the verb read from its target: `x_` and a snake_case
                word.
            required (bool | Unset): `true` is a 409 while a source links no target.
            description (None | str | Unset):
    """

    inverse: str | Unset = UNSET
    required: bool | Unset = UNSET
    description: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        inverse = self.inverse

        required = self.required

        description: None | str | Unset
        if isinstance(self.description, Unset):
            description = UNSET
        else:
            description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if inverse is not UNSET:
            field_dict["inverse"] = inverse
        if required is not UNSET:
            field_dict["required"] = required
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        inverse = d.pop("inverse", UNSET)

        required = d.pop("required", UNSET)

        def _parse_description(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        description = _parse_description(d.pop("description", UNSET))

        entity_relation_changes = cls(
            inverse=inverse,
            required=required,
            description=description,
        )

        entity_relation_changes.additional_properties = d
        return entity_relation_changes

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
