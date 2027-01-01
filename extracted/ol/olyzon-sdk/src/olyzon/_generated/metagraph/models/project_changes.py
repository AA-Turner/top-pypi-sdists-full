from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.project_changes_properties import ProjectChangesProperties


T = TypeVar("T", bound="ProjectChanges")


@_attrs_define
class ProjectChanges:
    """Changes to a project: its name, and its place: a new `parentId` moves
    it, with everything under it, and `before` places it among its parent's
    children (the new one's, or its own).

        Attributes:
            name (str | Unset): A project's name: at least one non-blank character, stored trimmed.
            parent_id (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
            before (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
            properties (ProjectChangesProperties | Unset): Custom values to change, by key: only those given change, `null`
                clearing one; an extensible select takes a label too.
    """

    name: str | Unset = UNSET
    parent_id: str | Unset = UNSET
    before: str | Unset = UNSET
    properties: ProjectChangesProperties | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.project_changes_properties import ProjectChangesProperties  # noqa: PLC0415

        name = self.name

        parent_id = self.parent_id

        before = self.before

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if parent_id is not UNSET:
            field_dict["parentId"] = parent_id
        if before is not UNSET:
            field_dict["before"] = before
        if properties is not UNSET:
            field_dict["properties"] = properties

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.project_changes_properties import ProjectChangesProperties  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        parent_id = d.pop("parentId", UNSET)

        before = d.pop("before", UNSET)

        _properties = d.pop("properties", UNSET)
        properties: ProjectChangesProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = ProjectChangesProperties.from_dict(_properties)

        project_changes = cls(
            name=name,
            parent_id=parent_id,
            before=before,
            properties=properties,
        )

        project_changes.additional_properties = d
        return project_changes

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
