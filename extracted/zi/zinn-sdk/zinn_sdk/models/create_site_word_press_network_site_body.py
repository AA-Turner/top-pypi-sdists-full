from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CreateSiteWordPressNetworkSiteBody")


@_attrs_define
class CreateSiteWordPressNetworkSiteBody:
    """
    Attributes:
        slug (str):  Example: shop.
        title (str):  Example: Shop.
    """

    slug: str
    title: str

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "title": title,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        title = d.pop("title")

        create_site_word_press_network_site_body = cls(
            slug=slug,
            title=title,
        )

        return create_site_word_press_network_site_body
