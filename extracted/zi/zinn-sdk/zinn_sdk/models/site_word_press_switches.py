from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressSwitches")


@_attrs_define
class SiteWordPressSwitches:
    """Search-engine visibility and debug mode as the site reports them. Empty where the platform hosting the site has no
    such switches.

        Attributes:
            search_engines_visible (bool | Unset): False when WordPress's "Discourage search engines" is ticked
                (`blog_public` = 0).
            debug_mode (bool | Unset): True when `WP_DEBUG` is on in `wp-config.php`.
    """

    search_engines_visible: bool | Unset = UNSET
    debug_mode: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        search_engines_visible = self.search_engines_visible

        debug_mode = self.debug_mode

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if search_engines_visible is not UNSET:
            field_dict["search_engines_visible"] = search_engines_visible
        if debug_mode is not UNSET:
            field_dict["debug_mode"] = debug_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        search_engines_visible = d.pop("search_engines_visible", UNSET)

        debug_mode = d.pop("debug_mode", UNSET)

        site_word_press_switches = cls(
            search_engines_visible=search_engines_visible,
            debug_mode=debug_mode,
        )

        return site_word_press_switches
