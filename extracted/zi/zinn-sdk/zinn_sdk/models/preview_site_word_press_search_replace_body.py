from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PreviewSiteWordPressSearchReplaceBody")


@_attrs_define
class PreviewSiteWordPressSearchReplaceBody:
    """
    Attributes:
        search (str):  Example: http://example.com.
        replace (str):  Example: https://example.com.
        tables (list[str] | Unset):
    """

    search: str
    replace: str
    tables: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        search = self.search

        replace = self.replace

        tables: list[str] | Unset = UNSET
        if not isinstance(self.tables, Unset):
            tables = self.tables

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "search": search,
                "replace": replace,
            }
        )
        if tables is not UNSET:
            field_dict["tables"] = tables

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        search = d.pop("search")

        replace = d.pop("replace")

        tables = cast(list[str], d.pop("tables", UNSET))

        preview_site_word_press_search_replace_body = cls(
            search=search,
            replace=replace,
            tables=tables,
        )

        return preview_site_word_press_search_replace_body
