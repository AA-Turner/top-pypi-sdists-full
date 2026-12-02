from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.reseller_plugin_affiliates_skipped_item_reason import ResellerPluginAffiliatesSkippedItemReason

T = TypeVar("T", bound="ResellerPluginAffiliatesSkippedItem")


@_attrs_define
class ResellerPluginAffiliatesSkippedItem:
    """
    Attributes:
        product_slug (str):
        product_title (str):
        reason (ResellerPluginAffiliatesSkippedItemReason):
    """

    product_slug: str
    product_title: str
    reason: ResellerPluginAffiliatesSkippedItemReason

    def to_dict(self) -> dict[str, Any]:
        product_slug = self.product_slug

        product_title = self.product_title

        reason = self.reason.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product_slug": product_slug,
                "product_title": product_title,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_slug = d.pop("product_slug")

        product_title = d.pop("product_title")

        reason = ResellerPluginAffiliatesSkippedItemReason(d.pop("reason"))

        reseller_plugin_affiliates_skipped_item = cls(
            product_slug=product_slug,
            product_title=product_title,
            reason=reason,
        )

        return reseller_plugin_affiliates_skipped_item
