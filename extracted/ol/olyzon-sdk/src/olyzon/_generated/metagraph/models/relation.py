from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.definition_owner import DefinitionOwner
from ..models.relation_cardinality import RelationCardinality
from ..types import UNSET, Unset

T = TypeVar("T", bound="Relation")


@_attrs_define
class Relation:
    """A relation an entity declares: its instances' links of a verb, to a
    target entity. Olyzon's (written by shady-provisioning) or the
    workspace's. Live (`@live`): each change is published to the org's
    members.

        Attributes:
            id (str): A relation's ID: `rel_` and a UUIDv7, its workspace's own.
            org (str): The workspace it is read in (Clerk org).
            verb (str): A relation's verb, or the verb read from its target: snake_case; a workspace's starts with `x_`.
            entity (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
                with `x_`.
            target (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
                with `x_`.
            inverse (str): A relation's verb, or the verb read from its target: snake_case; a workspace's starts with `x_`.
            cardinality (RelationCardinality): How many targets a source has, and sources a target: source:target.
            owner (DefinitionOwner): Whose definition it is: Olyzon's (written by shady-provisioning), or the workspace's.
            required (bool): Whether every source links at least one target.
            created_by (str): Who created it: `provisioning` for Olyzon's, which no one else changes.
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            version (int):
            description (str | Unset): What an entity or a relation is, to people and to the agent.
    """

    id: str
    org: str
    verb: str
    entity: str
    target: str
    inverse: str
    cardinality: RelationCardinality
    owner: DefinitionOwner
    required: bool
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        verb = self.verb

        entity = self.entity

        target = self.target

        inverse = self.inverse

        cardinality = self.cardinality.value

        owner = self.owner.value

        required = self.required

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "verb": verb,
                "entity": entity,
                "target": target,
                "inverse": inverse,
                "cardinality": cardinality,
                "owner": owner,
                "required": required,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        verb = d.pop("verb")

        entity = d.pop("entity")

        target = d.pop("target")

        inverse = d.pop("inverse")

        cardinality = RelationCardinality(d.pop("cardinality"))

        owner = DefinitionOwner(d.pop("owner"))

        required = d.pop("required")

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        description = d.pop("description", UNSET)

        relation = cls(
            id=id,
            org=org,
            verb=verb,
            entity=entity,
            target=target,
            inverse=inverse,
            cardinality=cardinality,
            owner=owner,
            required=required,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            description=description,
        )

        relation.additional_properties = d
        return relation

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
