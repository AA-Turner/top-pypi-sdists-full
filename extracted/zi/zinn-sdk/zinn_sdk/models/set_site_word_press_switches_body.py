from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteWordPressSwitchesBody")


@_attrs_define
class SetSiteWordPressSwitchesBody:
    """
    Attributes:
        search_engines_visible (bool | Unset): False ticks WordPress's "Discourage search engines" setting. Example:
            True.
        debug_mode (bool | Unset): Sets `WP_DEBUG` in `wp-config.php`. Example: False.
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

        set_site_word_press_switches_body = cls(
            search_engines_visible=search_engines_visible,
            debug_mode=debug_mode,
        )

        return set_site_word_press_switches_body
