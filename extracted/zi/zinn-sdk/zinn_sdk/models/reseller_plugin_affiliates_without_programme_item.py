from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerPluginAffiliatesWithoutProgrammeItem")


@_attrs_define
class ResellerPluginAffiliatesWithoutProgrammeItem:
    """
    Attributes:
        product_slug (str):
        product_title (str):
    """

    product_slug: str
    product_title: str

    def to_dict(self) -> dict[str, Any]:
        product_slug = self.product_slug

        product_title = self.product_title

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product_slug": product_slug,
                "product_title": product_title,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_slug = d.pop("product_slug")

        product_title = d.pop("product_title")

        reseller_plugin_affiliates_without_programme_item = cls(
            product_slug=product_slug,
            product_title=product_title,
        )

        return reseller_plugin_affiliates_without_programme_item
