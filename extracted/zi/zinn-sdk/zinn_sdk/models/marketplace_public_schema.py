from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_field_definition import MarketplaceFieldDefinition


T = TypeVar("T", bound="MarketplacePublicSchema")


@_attrs_define
class MarketplacePublicSchema:
    """
    Attributes:
        key (str):
        name (str):
        schema_version (int):
        field_schema (list[MarketplaceFieldDefinition]):
    """

    key: str
    name: str
    schema_version: int
    field_schema: list[MarketplaceFieldDefinition]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        schema_version = self.schema_version

        field_schema = []
        for field_schema_item_data in self.field_schema:
            field_schema_item = field_schema_item_data.to_dict()
            field_schema.append(field_schema_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "schema_version": schema_version,
                "field_schema": field_schema,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_field_definition import MarketplaceFieldDefinition  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        schema_version = d.pop("schema_version")

        field_schema = []
        _field_schema = d.pop("field_schema")
        for field_schema_item_data in _field_schema:
            field_schema_item = MarketplaceFieldDefinition.from_dict(field_schema_item_data)

            field_schema.append(field_schema_item)

        marketplace_public_schema = cls(
            key=key,
            name=name,
            schema_version=schema_version,
            field_schema=field_schema,
        )

        marketplace_public_schema.additional_properties = d
        return marketplace_public_schema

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
