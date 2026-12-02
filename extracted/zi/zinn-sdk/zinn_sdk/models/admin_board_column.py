from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminBoardColumn")


@_attrs_define
class AdminBoardColumn:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        position (int):
        visibility (str):
        wip_limit (int | None):
        card_count (int):
    """

    id: UUID
    name: str
    position: int
    visibility: str
    wip_limit: int | None
    card_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        position = self.position

        visibility = self.visibility

        wip_limit: int | None
        wip_limit = self.wip_limit

        card_count = self.card_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "position": position,
                "visibility": visibility,
                "wip_limit": wip_limit,
                "card_count": card_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        position = d.pop("position")

        visibility = d.pop("visibility")

        def _parse_wip_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wip_limit = _parse_wip_limit(d.pop("wip_limit"))

        card_count = d.pop("card_count")

        admin_board_column = cls(
            id=id,
            name=name,
            position=position,
            visibility=visibility,
            wip_limit=wip_limit,
            card_count=card_count,
        )

        admin_board_column.additional_properties = d
        return admin_board_column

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
