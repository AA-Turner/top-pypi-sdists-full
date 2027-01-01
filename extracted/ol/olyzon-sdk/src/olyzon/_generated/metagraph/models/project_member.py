from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.access_level import AccessLevel
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProjectMember")


@_attrs_define
class ProjectMember:
    """A person's membership of a project. Live (`@live`): each change is
    published to who may reach the project (`watchProjectMembers`,
    `watchProjectMember` in the TypeScript SDK), the member included.

        Attributes:
            id (str): `<projectId>:<principal>`: its live events' ID.
            org (str): The workspace (Clerk org) it belongs to.
            project_id (str): A project's ID: `prj_` and a UUIDv7, which orders IDs by creation.
            principal (str): A person's ID (Clerk's): `user_…`.
            level (AccessLevel): A level on a project: view, edit, full access.
            owner_id (str): The project's owner, never a member: with `metagraph:write`, they share it.
            access (AccessLevel): A level on a project: view, edit, full access.
            created_by (str): Who added it, never changed by a later change of level.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last change of level; its creation until then.
            version (int): 1 at its creation, one more at each change: its `ETag`.
    """

    id: str
    org: str
    project_id: str
    principal: str
    level: AccessLevel
    owner_id: str
    access: AccessLevel
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        project_id = self.project_id

        principal = self.principal

        level = self.level.value

        owner_id = self.owner_id

        access = self.access.value

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "projectId": project_id,
                "principal": principal,
                "level": level,
                "ownerId": owner_id,
                "access": access,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        project_id = d.pop("projectId")

        principal = d.pop("principal")

        level = AccessLevel(d.pop("level"))

        owner_id = d.pop("ownerId")

        access = AccessLevel(d.pop("access"))

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        project_member = cls(
            id=id,
            org=org,
            project_id=project_id,
            principal=principal,
            level=level,
            owner_id=owner_id,
            access=access,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
        )

        project_member.additional_properties = d
        return project_member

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
