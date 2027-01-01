from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Item")


@_attrs_define
class Item:
    """An item of the session's org. Live (`@live`): each change is published to
    the org's members (`watchItems`, `watchItem` in the TypeScript SDK). A
    Pulumi resource too (`olyzon:template:Item` in the Pulumi provider).

        Attributes:
            id (str): An item's ID: `itm_` and a UUIDv7, which orders IDs by creation.
            org (str): The workspace (Clerk org) it belongs to.
            name (str): A name shown in lists: at least one non-blank character, stored trimmed.
            created_by (str): Who created it: the session's subject, a person (`user_…`) or an org's
                API key. With `template:write`, its creator changes and deletes it.
            created_at (datetime.datetime):
            updated_at (datetime.datetime): Its last change; its creation until then.
            version (int): 1 at its creation, one more at each change: its `ETag`.
            description (str | Unset): What the item is about, for people.
            shelf_id (str | Unset): A shelf's ID: `shf_` and a UUIDv7.
    """

    id: str
    org: str
    name: str
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    description: str | Unset = UNSET
    shelf_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        org = self.org

        name = self.name

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        description = self.description

        shelf_id = self.shelf_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org": org,
                "name": name,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if shelf_id is not UNSET:
            field_dict["shelfId"] = shelf_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        name = d.pop("name")

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        description = d.pop("description", UNSET)

        shelf_id = d.pop("shelfId", UNSET)

        item = cls(
            id=id,
            org=org,
            name=name,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            description=description,
            shelf_id=shelf_id,
        )

        item.additional_properties = d
        return item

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
