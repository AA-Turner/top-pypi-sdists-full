from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_field_definition import MarketplaceFieldDefinition


T = TypeVar("T", bound="MarketplaceSchemaVersion")


@_attrs_define
class MarketplaceSchemaVersion:
    """
    Attributes:
        id (UUID):
        version (int):
        field_count (int):
        field_schema (list[MarketplaceFieldDefinition]):
        created_by (str):
        created_at (datetime.datetime):
    """

    id: UUID
    version: int
    field_count: int
    field_schema: list[MarketplaceFieldDefinition]
    created_by: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        version = self.version

        field_count = self.field_count

        field_schema = []
        for field_schema_item_data in self.field_schema:
            field_schema_item = field_schema_item_data.to_dict()
            field_schema.append(field_schema_item)

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "version": version,
                "field_count": field_count,
                "field_schema": field_schema,
                "created_by": created_by,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_field_definition import MarketplaceFieldDefinition  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        version = d.pop("version")

        field_count = d.pop("field_count")

        field_schema = []
        _field_schema = d.pop("field_schema")
        for field_schema_item_data in _field_schema:
            field_schema_item = MarketplaceFieldDefinition.from_dict(field_schema_item_data)

            field_schema.append(field_schema_item)

        created_by = d.pop("created_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        marketplace_schema_version = cls(
            id=id,
            version=version,
            field_count=field_count,
            field_schema=field_schema,
            created_by=created_by,
            created_at=created_at,
        )

        marketplace_schema_version.additional_properties = d
        return marketplace_schema_version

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
