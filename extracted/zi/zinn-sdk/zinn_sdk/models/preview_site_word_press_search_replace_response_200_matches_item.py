from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PreviewSiteWordPressSearchReplaceResponse200MatchesItem")


@_attrs_define
class PreviewSiteWordPressSearchReplaceResponse200MatchesItem:
    """
    Attributes:
        table (str):
        column (str):
        replacements (int):
    """

    table: str
    column: str
    replacements: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        table = self.table

        column = self.column

        replacements = self.replacements

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "table": table,
                "column": column,
                "replacements": replacements,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        table = d.pop("table")

        column = d.pop("column")

        replacements = d.pop("replacements")

        preview_site_word_press_search_replace_response_200_matches_item = cls(
            table=table,
            column=column,
            replacements=replacements,
        )

        preview_site_word_press_search_replace_response_200_matches_item.additional_properties = d
        return preview_site_word_press_search_replace_response_200_matches_item

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
