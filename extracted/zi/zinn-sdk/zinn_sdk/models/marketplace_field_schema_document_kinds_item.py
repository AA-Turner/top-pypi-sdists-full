from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_field_kind import MarketplaceFieldKind

T = TypeVar("T", bound="MarketplaceFieldSchemaDocumentKindsItem")


@_attrs_define
class MarketplaceFieldSchemaDocumentKindsItem:
    """
    Attributes:
        value (MarketplaceFieldKind): What a field holds, and therefore how every surface treats it.

            ⛔ Adding a member is a spec change, not a local one: the public renderer switches over this union with
            `assertNever`, so a new kind the frontend has no control for fails the `typescript` job rather than rendering a
            blank box. That is the intended cost.
        label (str):
        facetable (bool):
    """

    value: MarketplaceFieldKind
    label: str
    facetable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value.value

        label = self.label

        facetable = self.facetable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "label": label,
                "facetable": facetable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = MarketplaceFieldKind(d.pop("value"))

        label = d.pop("label")

        facetable = d.pop("facetable")

        marketplace_field_schema_document_kinds_item = cls(
            value=value,
            label=label,
            facetable=facetable,
        )

        marketplace_field_schema_document_kinds_item.additional_properties = d
        return marketplace_field_schema_document_kinds_item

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
