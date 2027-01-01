from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.node_search_hit_access import NodeSearchHitAccess
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.node_search_project import NodeSearchProject


T = TypeVar("T", bound="NodeSearchHit")


@_attrs_define
class NodeSearchHit:
    """An instance found by its name.

    Attributes:
        id (str): A node's ID: its entity's prefix and a UUIDv7.
        name (str): A node's name: at least one non-blank character, stored trimmed.
        entity (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
            with `x_`.
        project (NodeSearchProject): The project a found instance is in.
        access (NodeSearchHitAccess): Whether the caller may change it (`write`, a `manage` level included) or only read
            it.
    """

    id: str
    name: str
    entity: str
    project: NodeSearchProject
    access: NodeSearchHitAccess
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.node_search_project import NodeSearchProject  # noqa: PLC0415

        id = self.id

        name = self.name

        entity = self.entity

        project = self.project.to_dict()

        access = self.access.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "entity": entity,
                "project": project,
                "access": access,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.node_search_project import NodeSearchProject  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        entity = d.pop("entity")

        project = NodeSearchProject.from_dict(d.pop("project"))

        access = NodeSearchHitAccess(d.pop("access"))

        node_search_hit = cls(
            id=id,
            name=name,
            entity=entity,
            project=project,
            access=access,
        )

        node_search_hit.additional_properties = d
        return node_search_hit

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
