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
        debug_log (bool | Unset): Sets `WP_DEBUG_LOG` (errors written to `wp-content/debug.log`). Example: False.
        debug_display (bool | Unset): Sets `WP_DEBUG_DISPLAY` (errors printed on the page). Example: False.
        script_debug (bool | Unset): Sets `SCRIPT_DEBUG` (unminified core CSS and JavaScript). Example: False.
        save_queries (bool | Unset): Sets `SAVEQUERIES` (every database query kept for the request). Example: False.
    """

    search_engines_visible: bool | Unset = UNSET
    debug_mode: bool | Unset = UNSET
    debug_log: bool | Unset = UNSET
    debug_display: bool | Unset = UNSET
    script_debug: bool | Unset = UNSET
    save_queries: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        search_engines_visible = self.search_engines_visible

        debug_mode = self.debug_mode

        debug_log = self.debug_log

        debug_display = self.debug_display

        script_debug = self.script_debug

        save_queries = self.save_queries

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if search_engines_visible is not UNSET:
            field_dict["search_engines_visible"] = search_engines_visible
        if debug_mode is not UNSET:
            field_dict["debug_mode"] = debug_mode
        if debug_log is not UNSET:
            field_dict["debug_log"] = debug_log
        if debug_display is not UNSET:
            field_dict["debug_display"] = debug_display
        if script_debug is not UNSET:
            field_dict["script_debug"] = script_debug
        if save_queries is not UNSET:
            field_dict["save_queries"] = save_queries

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        search_engines_visible = d.pop("search_engines_visible", UNSET)

        debug_mode = d.pop("debug_mode", UNSET)

        debug_log = d.pop("debug_log", UNSET)

        debug_display = d.pop("debug_display", UNSET)

        script_debug = d.pop("script_debug", UNSET)

        save_queries = d.pop("save_queries", UNSET)

        set_site_word_press_switches_body = cls(
            search_engines_visible=search_engines_visible,
            debug_mode=debug_mode,
            debug_log=debug_log,
            debug_display=debug_display,
            script_debug=script_debug,
            save_queries=save_queries,
        )

        return set_site_word_press_switches_body
