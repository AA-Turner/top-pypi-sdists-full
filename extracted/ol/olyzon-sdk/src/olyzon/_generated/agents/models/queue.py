from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.queued_message import QueuedMessage


T = TypeVar("T", bound="Queue")


@_attrs_define
class Queue:
    """A conversation's queue, first to be released first.

    Attributes:
        version (int): One more at each change of the queue: its `ETag`.
        paused (bool): Its creator's pause: while set, nothing leaves the queue by itself.
        items (list[QueuedMessage]): At most 100.
    """

    version: int
    paused: bool
    items: list[QueuedMessage]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.queued_message import QueuedMessage  # noqa: PLC0415

        version = self.version

        paused = self.paused

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "paused": paused,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.queued_message import QueuedMessage  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        paused = d.pop("paused")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = QueuedMessage.from_dict(items_item_data)

            items.append(items_item)

        queue = cls(
            version=version,
            paused=paused,
            items=items,
        )

        queue.additional_properties = d
        return queue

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
