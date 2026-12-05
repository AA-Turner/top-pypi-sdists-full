from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressDebugLog")


@_attrs_define
class SiteWordPressDebugLog:
    """The end of a WordPress site's debug log. Only `supported` is present where the platform hosting the site has no
    debug log surface.

        Attributes:
            supported (bool): False where this platform cannot read the site's debug log.
            exists (bool | Unset): False when WordPress has not written a log file yet.
            size_bytes (int | Unset): The whole log file's size. Example: 728903.
            custom_path (bool | Unset): True when `WP_DEBUG_LOG` names a path other than `wp-content/debug.log`.
            lines (list[str] | Unset): The last lines of the log, oldest first.
            truncated (bool | Unset): True when the log holds older lines than `lines` shows.
    """

    supported: bool
    exists: bool | Unset = UNSET
    size_bytes: int | Unset = UNSET
    custom_path: bool | Unset = UNSET
    lines: list[str] | Unset = UNSET
    truncated: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        exists = self.exists

        size_bytes = self.size_bytes

        custom_path = self.custom_path

        lines: list[str] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = self.lines

        truncated = self.truncated

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "supported": supported,
            }
        )
        if exists is not UNSET:
            field_dict["exists"] = exists
        if size_bytes is not UNSET:
            field_dict["size_bytes"] = size_bytes
        if custom_path is not UNSET:
            field_dict["custom_path"] = custom_path
        if lines is not UNSET:
            field_dict["lines"] = lines
        if truncated is not UNSET:
            field_dict["truncated"] = truncated

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        supported = d.pop("supported")

        exists = d.pop("exists", UNSET)

        size_bytes = d.pop("size_bytes", UNSET)

        custom_path = d.pop("custom_path", UNSET)

        lines = cast(list[str], d.pop("lines", UNSET))

        truncated = d.pop("truncated", UNSET)

        site_word_press_debug_log = cls(
            supported=supported,
            exists=exists,
            size_bytes=size_bytes,
            custom_path=custom_path,
            lines=lines,
            truncated=truncated,
        )

        return site_word_press_debug_log
