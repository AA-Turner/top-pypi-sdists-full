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
            debug_log (bool | Unset): True when `WP_DEBUG_LOG` is on or names a log file (P3-076).
            debug_display (bool | Unset): True when `WP_DEBUG_DISPLAY` is on. An absent constant reads true, as WordPress
                itself defaults it.
            script_debug (bool | Unset): True when `SCRIPT_DEBUG` is on.
            save_queries (bool | Unset): True when `SAVEQUERIES` is on.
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

        site_word_press_switches = cls(
            search_engines_visible=search_engines_visible,
            debug_mode=debug_mode,
            debug_log=debug_log,
            debug_display=debug_display,
            script_debug=script_debug,
            save_queries=save_queries,
        )

        return site_word_press_switches
