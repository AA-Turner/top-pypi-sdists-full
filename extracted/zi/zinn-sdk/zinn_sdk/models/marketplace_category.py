from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceCategory")


@_attrs_define
class MarketplaceCategory:
    """A node in one vertical's category tree.

    Attributes:
        id (UUID):
        marketplace_id (UUID):
        parent_id (None | UUID):
        key (str): Unique **within a vertical**, not globally - finance is a real category of both guest posts and
            websites for sale. Permanent, and it may not contain a slash: the path is slash-joined, so a key containing one
            would make a two-level path indistinguishable from a one-level path. Example: high-da.
        name (str):
        description (str):
        path (str): Slash-joined ancestor keys ending in this node's key. **Derived** - maintained by the engine on
            every move, never set by a caller. Example: pbn/high-da.
        depth (int): Root is 0.
        position (int):
        archived (bool):
    """

    id: UUID
    marketplace_id: UUID
    parent_id: None | UUID
    key: str
    name: str
    description: str
    path: str
    depth: int
    position: int
    archived: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        marketplace_id = str(self.marketplace_id)

        parent_id: None | str
        if isinstance(self.parent_id, UUID):
            parent_id = str(self.parent_id)
        else:
            parent_id = self.parent_id

        key = self.key

        name = self.name

        description = self.description

        path = self.path

        depth = self.depth

        position = self.position

        archived = self.archived

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "marketplace_id": marketplace_id,
                "parent_id": parent_id,
                "key": key,
                "name": name,
                "description": description,
                "path": path,
                "depth": depth,
                "position": position,
                "archived": archived,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        marketplace_id = UUID(d.pop("marketplace_id"))

        def _parse_parent_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                parent_id_type_0 = UUID(data)

                return parent_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        parent_id = _parse_parent_id(d.pop("parent_id"))

        key = d.pop("key")

        name = d.pop("name")

        description = d.pop("description")

        path = d.pop("path")

        depth = d.pop("depth")

        position = d.pop("position")

        archived = d.pop("archived")

        marketplace_category = cls(
            id=id,
            marketplace_id=marketplace_id,
            parent_id=parent_id,
            key=key,
            name=name,
            description=description,
            path=path,
            depth=depth,
            position=position,
            archived=archived,
        )

        marketplace_category.additional_properties = d
        return marketplace_category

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
