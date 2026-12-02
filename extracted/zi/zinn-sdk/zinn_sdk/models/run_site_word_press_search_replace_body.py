from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RunSiteWordPressSearchReplaceBody")


@_attrs_define
class RunSiteWordPressSearchReplaceBody:
    """
    Attributes:
        search (str): The string to find. Must not be blank: an empty search matches every row in the customer's
            database. Example: http://example.com.
        replace (str): What to put in its place. May be empty — deleting a string throughout the database is a
            legitimate migration step. Example: https://example.com.
        tables (list[str] | Unset): P3-094. The tables to rewrite, as the preview listed them; absent means every table
            (`--all-tables`). Names only, MySQL's unquoted alphabet. Example: ['wp_posts', 'wp_postmeta'].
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

        run_site_word_press_search_replace_body = cls(
            search=search,
            replace=replace,
            tables=tables,
        )

        return run_site_word_press_search_replace_body
