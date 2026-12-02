from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminBoard")


@_attrs_define
class AdminBoard:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (None | str): The owning organization's name, or null when the org row cannot be resolved. Null is
            never replaced by the id: an operator must be able to tell an unnamed organization from an unresolvable one.
        client_org_id (None | UUID):
        client_org_name (None | str):
        archived (bool):
        column_count (int):
        card_count (int):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    name: str
    org_id: UUID
    org_name: None | str
    client_org_id: None | UUID
    client_org_name: None | str
    archived: bool
    column_count: int
    card_count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        org_id = str(self.org_id)

        org_name: None | str
        org_name = self.org_name

        client_org_id: None | str
        if isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        client_org_name: None | str
        client_org_name = self.client_org_name

        archived = self.archived

        column_count = self.column_count

        card_count = self.card_count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "org_id": org_id,
                "org_name": org_name,
                "client_org_id": client_org_id,
                "client_org_name": client_org_name,
                "archived": archived,
                "column_count": column_count,
                "card_count": card_count,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        org_id = UUID(d.pop("org_id"))

        def _parse_org_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        org_name = _parse_org_name(d.pop("org_name"))

        def _parse_client_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_1 = UUID(data)

                return client_org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id"))

        def _parse_client_org_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        client_org_name = _parse_client_org_name(d.pop("client_org_name"))

        archived = d.pop("archived")

        column_count = d.pop("column_count")

        card_count = d.pop("card_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        admin_board = cls(
            id=id,
            name=name,
            org_id=org_id,
            org_name=org_name,
            client_org_id=client_org_id,
            client_org_name=client_org_name,
            archived=archived,
            column_count=column_count,
            card_count=card_count,
            created_at=created_at,
            updated_at=updated_at,
        )

        admin_board.additional_properties = d
        return admin_board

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
