from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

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
        restore_point (None | Unset | UUID): P3-066: on the response to a manual update only, the id of the backup taken
            just before it (one point covers a burst of updates made within 15 minutes, so "update all" restores to the site
            before the first). `POST /v1/sites/{siteId}/backups/restore` with this id is "Undo this update". `null` where
            the platform cannot take one. Never set on a plain read.
        installed (ZinnPluginInstalled | Unset): Present only in the answer to `installSiteZinnPlugin`: what was
            installed and from where.
    """

    data: list[SiteWordPressPlugin]
    stack_cache_installed: bool
    recommendations: list[ZinnPluginRecommendation]
    restore_point: None | Unset | UUID = UNSET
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

        restore_point: None | str | Unset
        if isinstance(self.restore_point, Unset):
            restore_point = UNSET
        elif isinstance(self.restore_point, UUID):
            restore_point = str(self.restore_point)
        else:
            restore_point = self.restore_point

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
        if restore_point is not UNSET:
            field_dict["restore_point"] = restore_point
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

        def _parse_restore_point(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_point_type_0 = UUID(data)

                return restore_point_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        restore_point = _parse_restore_point(d.pop("restore_point", UNSET))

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
            restore_point=restore_point,
            installed=installed,
        )

        return site_word_press_plugin_list
