from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.footprint_run_detail_plugin_recommendations_item_category import (
    FootprintRunDetailPluginRecommendationsItemCategory,
)

if TYPE_CHECKING:
    from ..models.footprint_run_detail_plugin_recommendations_item_sites_item import (
        FootprintRunDetailPluginRecommendationsItemSitesItem,
    )


T = TypeVar("T", bound="FootprintRunDetailPluginRecommendationsItem")


@_attrs_define
class FootprintRunDetailPluginRecommendationsItem:
    """
    Attributes:
        category (FootprintRunDetailPluginRecommendationsItemCategory):
        plugin (str):
        replaces (list[str]): Third-party plugin folders it replaces. Empty when the row is offered only because a
            hosted site is on a Footprint-Free line: ours are offered there even with nothing to replace (owner 2026-11-30).
        sites (list[FootprintRunDetailPluginRecommendationsItemSitesItem]):
    """

    category: FootprintRunDetailPluginRecommendationsItemCategory
    plugin: str
    replaces: list[str]
    sites: list[FootprintRunDetailPluginRecommendationsItemSitesItem]

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        plugin = self.plugin

        replaces = self.replaces

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "category": category,
                "plugin": plugin,
                "replaces": replaces,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_run_detail_plugin_recommendations_item_sites_item import (
            FootprintRunDetailPluginRecommendationsItemSitesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        category = FootprintRunDetailPluginRecommendationsItemCategory(d.pop("category"))

        plugin = d.pop("plugin")

        replaces = cast(list[str], d.pop("replaces"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = FootprintRunDetailPluginRecommendationsItemSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        footprint_run_detail_plugin_recommendations_item = cls(
            category=category,
            plugin=plugin,
            replaces=replaces,
            sites=sites,
        )

        return footprint_run_detail_plugin_recommendations_item
