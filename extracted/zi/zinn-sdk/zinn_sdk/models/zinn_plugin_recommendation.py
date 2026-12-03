from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.zinn_plugin_recommendation_category import ZinnPluginRecommendationCategory

T = TypeVar("T", bound="ZinnPluginRecommendation")


@_attrs_define
class ZinnPluginRecommendation:
    """
    Attributes:
        category (ZinnPluginRecommendationCategory):
        plugin (str): The Zinn® plugin's slug (what `installSiteZinnPlugin` takes). Example: zinn-seo.
        replaces (list[str]): The third-party plugin folders found on the site that it replaces. Empty on a Footprint-
            Free site: ours are offered there even with nothing to replace (owner 2026-11-30).
        installed (bool): The Zinn® plugin is already on the site; the advice is only to remove the duplicate, and there
            is nothing to install.
    """

    category: ZinnPluginRecommendationCategory
    plugin: str
    replaces: list[str]
    installed: bool

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        plugin = self.plugin

        replaces = self.replaces

        installed = self.installed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "category": category,
                "plugin": plugin,
                "replaces": replaces,
                "installed": installed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = ZinnPluginRecommendationCategory(d.pop("category"))

        plugin = d.pop("plugin")

        replaces = cast(list[str], d.pop("replaces"))

        installed = d.pop("installed")

        zinn_plugin_recommendation = cls(
            category=category,
            plugin=plugin,
            replaces=replaces,
            installed=installed,
        )

        return zinn_plugin_recommendation
