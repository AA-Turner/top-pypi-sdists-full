from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.entity import Entity
    from ..models.entity_property import EntityProperty


T = TypeVar("T", bound="VersionedEntitySchema")


@_attrs_define
class VersionedEntitySchema:
    """An entity, its relations and its properties, as they were at a schema version.

    Attributes:
        schema_version (int):
        entity (Entity): An entity of the ontology, as the session's workspace reads it: with
            its relations, Olyzon's and the workspace's, and the JSON Schema of its
            instances. Live (`@live`): each change is published to the org's
            members.
        properties (list[EntityProperty]):
    """

    schema_version: int
    entity: Entity
    properties: list[EntityProperty]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.entity import Entity  # noqa: PLC0415
        from ..models.entity_property import EntityProperty  # noqa: PLC0415

        schema_version = self.schema_version

        entity = self.entity.to_dict()

        properties = []
        for properties_item_data in self.properties:
            properties_item = properties_item_data.to_dict()
            properties.append(properties_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "schemaVersion": schema_version,
                "entity": entity,
                "properties": properties,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entity import Entity  # noqa: PLC0415
        from ..models.entity_property import EntityProperty  # noqa: PLC0415

        d = dict(src_dict)
        schema_version = d.pop("schemaVersion")

        entity = Entity.from_dict(d.pop("entity"))

        properties = []
        _properties = d.pop("properties")
        for properties_item_data in _properties:
            properties_item = EntityProperty.from_dict(properties_item_data)

            properties.append(properties_item)

        versioned_entity_schema = cls(
            schema_version=schema_version,
            entity=entity,
            properties=properties,
        )

        versioned_entity_schema.additional_properties = d
        return versioned_entity_schema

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
