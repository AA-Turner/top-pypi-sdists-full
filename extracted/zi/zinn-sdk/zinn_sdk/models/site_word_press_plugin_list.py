from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_word_press_plugin import SiteWordPressPlugin
    from ..models.zinn_plugin_installed import ZinnPluginInstalled
    from ..models.zinn_plugin_recommendation import ZinnPluginRecommendation


T = TypeVar("T", bound="SiteWordPressPluginList")


@_attrs_define
class SiteWordPressPluginList:
    """A site's plugins, plus the vendor's separate flag for the plugin it hides from the listing.

    Attributes:
        data (list[SiteWordPressPlugin]): The installed plugins.
        stack_cache_installed (bool): ⛔ **Cannot be derived from `data`.** this platform excludes its own server-side
            cache plugin from the listing, so a client deriving this flag from the rows would answer "not installed" for
            ever and the install button would never go away.
        recommendations (list[ZinnPluginRecommendation]): P5-071: the Zinn® plugin that does the same job as each third-
            party plugin installed (SEO, cache, translation, backup, chat, media offload), one per category. Only plugins
            our download server has a current release of; `[]` when nothing installed has a Zinn® equivalent.
        installed (ZinnPluginInstalled | Unset): Present only in the answer to `installSiteZinnPlugin`: what was
            installed and from where.
    """

    data: list[SiteWordPressPlugin]
    stack_cache_installed: bool
    recommendations: list[ZinnPluginRecommendation]
    installed: ZinnPluginInstalled | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        stack_cache_installed = self.stack_cache_installed

        recommendations = []
        for recommendations_item_data in self.recommendations:
            recommendations_item = recommendations_item_data.to_dict()
            recommendations.append(recommendations_item)

        installed: dict[str, Any] | Unset = UNSET
        if not isinstance(self.installed, Unset):
            installed = self.installed.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "stack_cache_installed": stack_cache_installed,
                "recommendations": recommendations,
            }
        )
        if installed is not UNSET:
            field_dict["installed"] = installed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_plugin import SiteWordPressPlugin  # noqa: PLC0415
        from ..models.zinn_plugin_installed import ZinnPluginInstalled  # noqa: PLC0415
        from ..models.zinn_plugin_recommendation import ZinnPluginRecommendation  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteWordPressPlugin.from_dict(data_item_data)

            data.append(data_item)

        stack_cache_installed = d.pop("stack_cache_installed")

        recommendations = []
        _recommendations = d.pop("recommendations")
        for recommendations_item_data in _recommendations:
            recommendations_item = ZinnPluginRecommendation.from_dict(recommendations_item_data)

            recommendations.append(recommendations_item)

        _installed = d.pop("installed", UNSET)
        installed: ZinnPluginInstalled | Unset
        if isinstance(_installed, Unset):
            installed = UNSET
        else:
            installed = ZinnPluginInstalled.from_dict(_installed)

        site_word_press_plugin_list = cls(
            data=data,
            stack_cache_installed=stack_cache_installed,
            recommendations=recommendations,
            installed=installed,
        )

        return site_word_press_plugin_list
