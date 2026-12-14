from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListManagedDatabaseReadCopiesResponse200CopiesItem")


@_attrs_define
class ListManagedDatabaseReadCopiesResponse200CopiesItem:
    """
    Attributes:
        id (UUID):
        order_line_id (None | UUID):
        created_at (datetime.datetime):
    """

    id: UUID
    order_line_id: None | UUID
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        order_line_id: None | str
        if isinstance(self.order_line_id, UUID):
            order_line_id = str(self.order_line_id)
        else:
            order_line_id = self.order_line_id

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "order_line_id": order_line_id,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_order_line_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_line_id_type_0 = UUID(data)

                return order_line_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        order_line_id = _parse_order_line_id(d.pop("order_line_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        list_managed_database_read_copies_response_200_copies_item = cls(
            id=id,
            order_line_id=order_line_id,
            created_at=created_at,
        )

        list_managed_database_read_copies_response_200_copies_item.additional_properties = d
        return list_managed_database_read_copies_response_200_copies_item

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
