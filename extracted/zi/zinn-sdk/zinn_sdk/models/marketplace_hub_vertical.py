from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_storefront_layout import MarketplaceStorefrontLayout
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_image import MarketplaceImage


T = TypeVar("T", bound="MarketplaceHubVertical")


@_attrs_define
class MarketplaceHubVertical:
    """
    Attributes:
        key (str):
        slug (str): The URL segment — `link-building`, never the key's `link_building`. ⛔ A search engine treats an
            underscore as a word JOINER and a hyphen as a separator, so serving the key would make `link_building` a single
            token on exactly the pages that carry the search volume. Served rather than derived on the client so a future
            per-locale slug changes every link with no frontend release; the underscored spelling still resolves and
            redirects here.
        name (str): Translated into the requested locale.
        storefront_layout (MarketplaceStorefrontLayout): How a vertical's results are laid out on the public storefront.
            Owner instruction 2026-08-08: *"layouts suited to what is sold — a guest post is a list/table, not a product
            card."* A column on the vertical rather than a constant in the frontend, so adding a vertical stays admin data
            entry (docs/83 §2).
        listing_count (int): Live listings. ⛔ Deliberately NOT accompanied by a "from $X": listings in one vertical are
            priced in whatever currency their Zinner® chose, so a minimum across them compares 900 JPY with 900 GBP and
            prints the smaller number.
        tagline (str | Unset):
        images (list[MarketplaceImage] | Unset): The storefront card's picture (s1014 J39): the cover of this vertical's
            newest listing that has one, or `[]` for an empty vertical. A real listing picture, never stock art.
    """

    key: str
    slug: str
    name: str
    storefront_layout: MarketplaceStorefrontLayout
    listing_count: int
    tagline: str | Unset = UNSET
    images: list[MarketplaceImage] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        slug = self.slug

        name = self.name

        storefront_layout = self.storefront_layout.value

        listing_count = self.listing_count

        tagline = self.tagline

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "slug": slug,
                "name": name,
                "storefront_layout": storefront_layout,
                "listing_count": listing_count,
            }
        )
        if tagline is not UNSET:
            field_dict["tagline"] = tagline
        if images is not UNSET:
            field_dict["images"] = images

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_image import MarketplaceImage  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        slug = d.pop("slug")

        name = d.pop("name")

        storefront_layout = MarketplaceStorefrontLayout(d.pop("storefront_layout"))

        listing_count = d.pop("listing_count")

        tagline = d.pop("tagline", UNSET)

        _images = d.pop("images", UNSET)
        images: list[MarketplaceImage] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = MarketplaceImage.from_dict(images_item_data)

                images.append(images_item)

        marketplace_hub_vertical = cls(
            key=key,
            slug=slug,
            name=name,
            storefront_layout=storefront_layout,
            listing_count=listing_count,
            tagline=tagline,
            images=images,
        )

        marketplace_hub_vertical.additional_properties = d
        return marketplace_hub_vertical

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
