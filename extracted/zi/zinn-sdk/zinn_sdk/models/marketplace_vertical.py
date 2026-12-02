from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_storefront_layout import MarketplaceStorefrontLayout
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVertical")


@_attrs_define
class MarketplaceVertical:
    """A marketplace vertical (docs/83 section 1) - the dimension above Category.

    Attributes:
        id (UUID):
        key (str): Permanent. Part of the public URL in every locale. Example: link_building.
        name (str):
        tagline (str):
        position (int):
        storefront_layout (MarketplaceStorefrontLayout): How a vertical's results are laid out on the public storefront.
            Owner instruction 2026-08-08: *"layouts suited to what is sold — a guest post is a list/table, not a product
            card."* A column on the vertical rather than a constant in the frontend, so adding a vertical stays admin data
            entry (docs/83 §2).
        archived (bool): Archived, never deleted - its public URLs must keep resolving.
        category_count (int | Unset): Live (non-archived) categories in this vertical.
    """

    id: UUID
    key: str
    name: str
    tagline: str
    position: int
    storefront_layout: MarketplaceStorefrontLayout
    archived: bool
    category_count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        name = self.name

        tagline = self.tagline

        position = self.position

        storefront_layout = self.storefront_layout.value

        archived = self.archived

        category_count = self.category_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "name": name,
                "tagline": tagline,
                "position": position,
                "storefront_layout": storefront_layout,
                "archived": archived,
            }
        )
        if category_count is not UNSET:
            field_dict["category_count"] = category_count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        name = d.pop("name")

        tagline = d.pop("tagline")

        position = d.pop("position")

        storefront_layout = MarketplaceStorefrontLayout(d.pop("storefront_layout"))

        archived = d.pop("archived")

        category_count = d.pop("category_count", UNSET)

        marketplace_vertical = cls(
            id=id,
            key=key,
            name=name,
            tagline=tagline,
            position=position,
            storefront_layout=storefront_layout,
            archived=archived,
            category_count=category_count,
        )

        marketplace_vertical.additional_properties = d
        return marketplace_vertical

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
