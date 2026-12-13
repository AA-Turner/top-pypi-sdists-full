from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_stock_import_request_source import SocialStockImportRequestSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialStockImportRequest")


@_attrs_define
class SocialStockImportRequest:
    """
    Attributes:
        item_id (str):
        source (SocialStockImportRequestSource | Unset):  Default: SocialStockImportRequestSource.WIKIMEDIA.
        alt_text (str | Unset):
        org_id (UUID | Unset):
    """

    item_id: str
    source: SocialStockImportRequestSource | Unset = SocialStockImportRequestSource.WIKIMEDIA
    alt_text: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        item_id = self.item_id

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        alt_text = self.alt_text

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "item_id": item_id,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
        if alt_text is not UNSET:
            field_dict["alt_text"] = alt_text
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        item_id = d.pop("item_id")

        _source = d.pop("source", UNSET)
        source: SocialStockImportRequestSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = SocialStockImportRequestSource(_source)

        alt_text = d.pop("alt_text", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        social_stock_import_request = cls(
            item_id=item_id,
            source=source,
            alt_text=alt_text,
            org_id=org_id,
        )

        social_stock_import_request.additional_properties = d
        return social_stock_import_request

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
