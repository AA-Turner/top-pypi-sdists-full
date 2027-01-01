from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.access_level import AccessLevel
from ..models.project_kind import ProjectKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.project_properties import ProjectProperties


T = TypeVar("T", bound="Project")


@_attrs_define
class Project:
    """A project of the session's org, as its caller sees it. Live (`@live`):
    each change is published to who may reach it (`watchProjects`,
    `watchProject` in the TypeScript SDK): the workspace's members for the
    root and a team space's projects, a private tree's people for its own.

        Attributes:
            id (str): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
            org (str): The workspace (Clerk org) it belongs to.
            name (str): A project's name: at least one non-blank character, stored trimmed.
            rank (str): Its place among its parent's children: they are in the order of their
                ranks, compared as byte strings (as JavaScript compares strings of
                ASCII), the lower first. Opaque: set by a creation's or a move's
                `before`.
            properties (ProjectProperties): The workspace's custom values, by key: as `GET /v1/graph/entities/project`
                describes them (its `schema`'s `properties`).
            owner_id (str): Who owns it: its creator until it is transferred, a person (`user_…`)
                or an org's API key; `metagraph` for the root and team spaces. With
                `metagraph:write`, its owner deletes and transfers it.
            kind (ProjectKind): What a project is in the tree.
            access (AccessLevel): A level on a project: view, edit, full access.
            created_by (str): Who created it, never changed: the session's subject, a person
                (`user_…`) or an org's API key; `metagraph` for the root project and
                private roots.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last change (a rename, a move); its creation until then.
            version (int): 1 at its creation, one more at each change: its `ETag`.
            parent_id (str | Unset): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
    """

    id: str
    org: str
    name: str
    rank: str
    properties: ProjectProperties
    owner_id: str
    kind: ProjectKind
    access: AccessLevel
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    parent_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.project_properties import ProjectProperties  # noqa: PLC0415

        id = self.id

        org = self.org

        name = self.name

        rank = self.rank

        properties = self.properties.to_dict()

        owner_id = self.owner_id

        kind = self.kind.value

        access = self.access.value

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        parent_id = self.parent_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "name": name,
                "rank": rank,
                "properties": properties,
                "ownerId": owner_id,
                "kind": kind,
                "access": access,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )
        if parent_id is not UNSET:
            field_dict["parentId"] = parent_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.project_properties import ProjectProperties  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        name = d.pop("name")

        rank = d.pop("rank")

        properties = ProjectProperties.from_dict(d.pop("properties"))

        owner_id = d.pop("ownerId")

        kind = ProjectKind(d.pop("kind"))

        access = AccessLevel(d.pop("access"))

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        parent_id = d.pop("parentId", UNSET)

        project = cls(
            id=id,
            org=org,
            name=name,
            rank=rank,
            properties=properties,
            owner_id=owner_id,
            kind=kind,
            access=access,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            parent_id=parent_id,
        )

        project.additional_properties = d
        return project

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
