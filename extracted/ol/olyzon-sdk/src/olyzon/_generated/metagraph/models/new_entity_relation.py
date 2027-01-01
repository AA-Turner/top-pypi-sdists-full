from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.relation_cardinality import RelationCardinality
from ..types import UNSET, Unset

T = TypeVar("T", bound="NewEntityRelation")


@_attrs_define
class NewEntityRelation:
    """A relation to add to an entity: its verb and inverse in the workspace's space (`x_…`).

    Attributes:
        verb (str): A workspace's relation's verb, or the verb read from its target: `x_` and a snake_case word.
        target (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
            with `x_`.
        inverse (str): A workspace's relation's verb, or the verb read from its target: `x_` and a snake_case word.
        cardinality (RelationCardinality): How many targets a source has, and sources a target: source:target.
        required (bool | Unset): Whether every source links at least one target: 409 while one links none. Default:
            False.
        description (str | Unset): What an entity or a relation is, to people and to the agent.
    """

    verb: str
    target: str
    inverse: str
    cardinality: RelationCardinality
    required: bool | Unset = False
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verb = self.verb

        target = self.target

        inverse = self.inverse

        cardinality = self.cardinality.value

        required = self.required

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verb": verb,
                "target": target,
                "inverse": inverse,
                "cardinality": cardinality,
            }
        )
        if required is not UNSET:
            field_dict["required"] = required
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        verb = d.pop("verb")

        target = d.pop("target")

        inverse = d.pop("inverse")

        cardinality = RelationCardinality(d.pop("cardinality"))

        required = d.pop("required", UNSET)

        description = d.pop("description", UNSET)

        new_entity_relation = cls(
            verb=verb,
            target=target,
            inverse=inverse,
            cardinality=cardinality,
            required=required,
            description=description,
        )

        new_entity_relation.additional_properties = d
        return new_entity_relation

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
