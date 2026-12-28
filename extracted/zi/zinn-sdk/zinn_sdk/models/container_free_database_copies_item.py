from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerFreeDatabaseCopiesItem")


@_attrs_define
class ContainerFreeDatabaseCopiesItem:
    """
    Attributes:
        id (UUID):
        taken_at (datetime.datetime):
        size_bytes (int):
    """

    id: UUID
    taken_at: datetime.datetime
    size_bytes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        taken_at = self.taken_at.isoformat()

        size_bytes = self.size_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "taken_at": taken_at,
                "size_bytes": size_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        taken_at = datetime.datetime.fromisoformat(d.pop("taken_at"))

        size_bytes = d.pop("size_bytes")

        container_free_database_copies_item = cls(
            id=id,
            taken_at=taken_at,
            size_bytes=size_bytes,
        )

        container_free_database_copies_item.additional_properties = d
        return container_free_database_copies_item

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
