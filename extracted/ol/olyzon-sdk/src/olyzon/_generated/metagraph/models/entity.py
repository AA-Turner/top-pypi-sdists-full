from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity_schema import EntitySchema
    from ..models.relation import Relation


T = TypeVar("T", bound="Entity")


@_attrs_define
class Entity:
    """An entity of the ontology, as the session's workspace reads it: with
    its relations, Olyzon's and the workspace's, and the JSON Schema of its
    instances. Live (`@live`): each change is published to the org's
    members.

        Attributes:
            id (str): An entity's ID: `ent_` and a UUIDv7, its workspace's own.
            key (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts with
                `x_`.
            org (str): The workspace it is read in (Clerk org).
            name (str): An entity's name, the label people see: stored trimmed.
            prefix (str): An entity's instances' ID prefix: three lowercase letters.
            memories (bool): Whether its instances hold memories (`/v1/graph/memories`).
            relations (list[Relation]): Its relations, by owner then verb.
            schema (EntitySchema): Its instances as a creation takes them (`name`, each of Olyzon's
                properties by its key, the workspace's in `properties`, `links`), as
                JSON Schema 2020-12: what the server checks,
                but the checks JSON Schema cannot say (a date not before another, a
                link's target of its verb's entity).
            created_by (str): Who created it: `provisioning` for Olyzon's, which no one else changes.
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            version (int): 1 at its creation, one more at each change: its `ETag`.
            schema_version (int): Its schema's version: the workspace's schema version at the last change
                of the entity, one of its properties or one of its relations
                (`listEntityChanges`). `getEntitySchema` answers it at any version.
            description (str | Unset): What an entity or a relation is, to people and to the agent.
    """

    id: str
    key: str
    org: str
    name: str
    prefix: str
    memories: bool
    relations: list[Relation]
    schema: EntitySchema
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    schema_version: int
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.entity_schema import EntitySchema  # noqa: PLC0415
        from ..models.relation import Relation  # noqa: PLC0415

        id = self.id

        key = self.key

        org = self.org

        name = self.name

        prefix = self.prefix

        memories = self.memories

        relations = []
        for relations_item_data in self.relations:
            relations_item = relations_item_data.to_dict()
            relations.append(relations_item)

        schema = self.schema.to_dict()

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        schema_version = self.schema_version

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "org": org,
                "name": name,
                "prefix": prefix,
                "memories": memories,
                "relations": relations,
                "schema": schema,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
                "schemaVersion": schema_version,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity_schema import EntitySchema  # noqa: PLC0415
        from ..models.relation import Relation  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        key = d.pop("key")

        org = d.pop("org")

        name = d.pop("name")

        prefix = d.pop("prefix")

        memories = d.pop("memories")

        relations = []
        _relations = d.pop("relations")
        for relations_item_data in _relations:
            relations_item = Relation.from_dict(relations_item_data)

            relations.append(relations_item)

        schema = EntitySchema.from_dict(d.pop("schema"))

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        schema_version = d.pop("schemaVersion")

        description = d.pop("description", UNSET)

        entity = cls(
            id=id,
            key=key,
            org=org,
            name=name,
            prefix=prefix,
            memories=memories,
            relations=relations,
            schema=schema,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            schema_version=schema_version,
            description=description,
        )

        entity.additional_properties = d
        return entity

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
