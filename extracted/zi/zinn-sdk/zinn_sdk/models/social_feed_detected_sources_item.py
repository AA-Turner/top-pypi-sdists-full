from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_feed_detected_sources_item_label import SocialFeedDetectedSourcesItemLabel
from ..models.social_feed_source_kind import SocialFeedSourceKind

if TYPE_CHECKING:
    from ..models.social_feed_detected_sources_item_categories_item import SocialFeedDetectedSourcesItemCategoriesItem


T = TypeVar("T", bound="SocialFeedDetectedSourcesItem")


@_attrs_define
class SocialFeedDetectedSourcesItem:
    """
    Attributes:
        kind (SocialFeedSourceKind): What the feed address is: an RSS / Atom feed, a JSON Feed, the WordPress posts API,
            the
            WooCommerce Store API products, a `/products.json` store catalogue, or an XML sitemap (a
            new address is a new item; its first path segment is its section).
        url (str):
        label (SocialFeedDetectedSourcesItemLabel):
        categories (list[SocialFeedDetectedSourcesItemCategoriesItem]):
    """

    kind: SocialFeedSourceKind
    url: str
    label: SocialFeedDetectedSourcesItemLabel
    categories: list[SocialFeedDetectedSourcesItemCategoriesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        url = self.url

        label = self.label.value

        categories = []
        for categories_item_data in self.categories:
            categories_item = categories_item_data.to_dict()
            categories.append(categories_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "url": url,
                "label": label,
                "categories": categories,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_feed_detected_sources_item_categories_item import (
            SocialFeedDetectedSourcesItemCategoriesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        kind = SocialFeedSourceKind(d.pop("kind"))

        url = d.pop("url")

        label = SocialFeedDetectedSourcesItemLabel(d.pop("label"))

        categories = []
        _categories = d.pop("categories")
        for categories_item_data in _categories:
            categories_item = SocialFeedDetectedSourcesItemCategoriesItem.from_dict(categories_item_data)

            categories.append(categories_item)

        social_feed_detected_sources_item = cls(
            kind=kind,
            url=url,
            label=label,
            categories=categories,
        )

        social_feed_detected_sources_item.additional_properties = d
        return social_feed_detected_sources_item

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
