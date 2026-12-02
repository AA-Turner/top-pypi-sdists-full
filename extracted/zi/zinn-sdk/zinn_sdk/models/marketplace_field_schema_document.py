from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_field_definition import MarketplaceFieldDefinition
    from ..models.marketplace_field_schema_document_kinds_item import MarketplaceFieldSchemaDocumentKindsItem


T = TypeVar("T", bound="MarketplaceFieldSchemaDocument")


@_attrs_define
class MarketplaceFieldSchemaDocument:
    """
    Attributes:
        listing_type_id (UUID):
        listing_type_key (str):
        listing_type_name (str):
        schema_version (int): Send this back with a `PUT`. A mismatch is a 409.
        field_schema (list[MarketplaceFieldDefinition]):
        kinds (list[MarketplaceFieldSchemaDocumentKindsItem]): The field kinds THIS engine knows, with whether each may
            be a filter.
    """

    listing_type_id: UUID
    listing_type_key: str
    listing_type_name: str
    schema_version: int
    field_schema: list[MarketplaceFieldDefinition]
    kinds: list[MarketplaceFieldSchemaDocumentKindsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        listing_type_id = str(self.listing_type_id)

        listing_type_key = self.listing_type_key

        listing_type_name = self.listing_type_name

        schema_version = self.schema_version

        field_schema = []
        for field_schema_item_data in self.field_schema:
            field_schema_item = field_schema_item_data.to_dict()
            field_schema.append(field_schema_item)

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.to_dict()
            kinds.append(kinds_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "listing_type_id": listing_type_id,
                "listing_type_key": listing_type_key,
                "listing_type_name": listing_type_name,
                "schema_version": schema_version,
                "field_schema": field_schema,
                "kinds": kinds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_field_definition import MarketplaceFieldDefinition  # noqa: PLC0415
        from ..models.marketplace_field_schema_document_kinds_item import MarketplaceFieldSchemaDocumentKindsItem  # noqa: PLC0415

        d = dict(src_dict)
        listing_type_id = UUID(d.pop("listing_type_id"))

        listing_type_key = d.pop("listing_type_key")

        listing_type_name = d.pop("listing_type_name")

        schema_version = d.pop("schema_version")

        field_schema = []
        _field_schema = d.pop("field_schema")
        for field_schema_item_data in _field_schema:
            field_schema_item = MarketplaceFieldDefinition.from_dict(field_schema_item_data)

            field_schema.append(field_schema_item)

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = MarketplaceFieldSchemaDocumentKindsItem.from_dict(kinds_item_data)

            kinds.append(kinds_item)

        marketplace_field_schema_document = cls(
            listing_type_id=listing_type_id,
            listing_type_key=listing_type_key,
            listing_type_name=listing_type_name,
            schema_version=schema_version,
            field_schema=field_schema,
            kinds=kinds,
        )

        marketplace_field_schema_document.additional_properties = d
        return marketplace_field_schema_document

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
