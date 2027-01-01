from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.access_level import AccessLevel
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.instance_properties import InstanceProperties
    from ..models.link import Link


T = TypeVar("T", bound="Instance")


@_attrs_define
class Instance:
    """A node of the session's workspace, an instance of its entity: its values
    and its outgoing links. Live (`@live`): each change is published to the
    org's members.

        Attributes:
            id (str): A node's ID: its entity's prefix and a UUIDv7.
            org (str): The workspace (Clerk org) it belongs to.
            entity (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
                with `x_`.
            name (str): A node's name: at least one non-blank character, stored trimmed.
            properties (InstanceProperties): The workspace's values, by key: Olyzon's are the instance's own fields.
            links (list[Link]): Its outgoing links, by verb then target.
            created_by (str): Who created it: the session's subject.
            access (AccessLevel): A level on a project: view, edit, full access.
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            version (int): 1 at its creation, one more at each change: its `ETag`.
            schema_version (int): Its entity's `schemaVersion` when its values were last written.
            folder (str | Unset): A folder in the sandbox, relative to the workspace's: the sandbox's own
                `ResourcePath` (olyzon-tv/shady-sandbox), plain names separated by `/`.
    """

    id: str
    org: str
    entity: str
    name: str
    properties: InstanceProperties
    links: list[Link]
    created_by: str
    access: AccessLevel
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    schema_version: int
    folder: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.instance_properties import InstanceProperties  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        id = self.id

        org = self.org

        entity = self.entity

        name = self.name

        properties = self.properties.to_dict()

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        created_by = self.created_by

        access = self.access.value

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        schema_version = self.schema_version

        folder = self.folder

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "entity": entity,
                "name": name,
                "properties": properties,
                "links": links,
                "createdBy": created_by,
                "access": access,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
                "schemaVersion": schema_version,
            }
        )
        if folder is not UNSET:
            field_dict["folder"] = folder

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.instance_properties import InstanceProperties  # noqa: PLC0415
        from ..models.link import Link  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        entity = d.pop("entity")

        name = d.pop("name")

        properties = InstanceProperties.from_dict(d.pop("properties"))

        links = []
        _links = d.pop("links")
        for links_item_data in _links:
            links_item = Link.from_dict(links_item_data)

            links.append(links_item)

        created_by = d.pop("createdBy")

        access = AccessLevel(d.pop("access"))

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        schema_version = d.pop("schemaVersion")

        folder = d.pop("folder", UNSET)

        instance = cls(
            id=id,
            org=org,
            entity=entity,
            name=name,
            properties=properties,
            links=links,
            created_by=created_by,
            access=access,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            schema_version=schema_version,
            folder=folder,
        )

        instance.additional_properties = d
        return instance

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
