from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.post_lead_store_share_lookup_body_items_item import PostLeadStoreShareLookupBodyItemsItem


T = TypeVar("T", bound="PostLeadStoreShareLookupBody")


@_attrs_define
class PostLeadStoreShareLookupBody:
    """
    Attributes:
        items (list[PostLeadStoreShareLookupBodyItemsItem]):
    """

    items: list[PostLeadStoreShareLookupBodyItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_lookup_body_items_item import PostLeadStoreShareLookupBodyItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PostLeadStoreShareLookupBodyItemsItem.from_dict(items_item_data)

            items.append(items_item)

        post_lead_store_share_lookup_body = cls(
            items=items,
        )

        post_lead_store_share_lookup_body.additional_properties = d
        return post_lead_store_share_lookup_body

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
