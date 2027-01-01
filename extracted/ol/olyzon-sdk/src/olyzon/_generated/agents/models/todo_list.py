from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.todo import Todo


T = TypeVar("T", bound="TodoList")


@_attrs_define
class TodoList:
    """A conversation's todo list, in the agent's order. Live (`@live`): each
    write is published to the conversation's creator, who reads it again.

        Attributes:
            id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
            items (list[Todo]): At most 50.
            version (int): 0 until the agent writes it, one more at each write: its `ETag`.
    """

    id: str
    items: list[Todo]
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.todo import Todo  # noqa: PLC0415

        id = self.id

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "items": items,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.todo import Todo  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = Todo.from_dict(items_item_data)

            items.append(items_item)

        version = d.pop("version")

        todo_list = cls(
            id=id,
            items=items,
            version=version,
        )

        todo_list.additional_properties = d
        return todo_list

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
