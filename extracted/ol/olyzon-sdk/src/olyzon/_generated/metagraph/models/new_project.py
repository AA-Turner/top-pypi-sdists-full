from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.new_project_kind import NewProjectKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.new_project_properties import NewProjectProperties


T = TypeVar("T", bound="NewProject")


@_attrs_define
class NewProject:
    """A project to create, in the session's org.

    Attributes:
        name (str): A project's name: at least one non-blank character, stored trimmed.
        parent_id (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        before (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
        kind (NewProjectKind | Unset): `team` for a team space, which only `metagraph:manage` creates. Absent:
            `project`.
        properties (NewProjectProperties | Unset): The workspace's custom values, by key; an extensible select takes a
            label too.
    """

    name: str
    parent_id: str | Unset = UNSET
    before: str | Unset = UNSET
    kind: NewProjectKind | Unset = UNSET
    properties: NewProjectProperties | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.new_project_properties import NewProjectProperties  # noqa: PLC0415

        name = self.name

        parent_id = self.parent_id

        before = self.before

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if parent_id is not UNSET:
            field_dict["parentId"] = parent_id
        if before is not UNSET:
            field_dict["before"] = before
        if kind is not UNSET:
            field_dict["kind"] = kind
        if properties is not UNSET:
            field_dict["properties"] = properties

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.new_project_properties import NewProjectProperties  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        parent_id = d.pop("parentId", UNSET)

        before = d.pop("before", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: NewProjectKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = NewProjectKind(_kind)

        _properties = d.pop("properties", UNSET)
        properties: NewProjectProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = NewProjectProperties.from_dict(_properties)

        new_project = cls(
            name=name,
            parent_id=parent_id,
            before=before,
            kind=kind,
            properties=properties,
        )

        new_project.additional_properties = d
        return new_project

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
