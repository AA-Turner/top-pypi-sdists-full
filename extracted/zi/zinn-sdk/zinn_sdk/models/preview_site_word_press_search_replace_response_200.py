from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.preview_site_word_press_search_replace_response_200_matches_item import (
        PreviewSiteWordPressSearchReplaceResponse200MatchesItem,
    )


T = TypeVar("T", bound="PreviewSiteWordPressSearchReplaceResponse200")


@_attrs_define
class PreviewSiteWordPressSearchReplaceResponse200:
    """
    Attributes:
        total (int):
        matches (list[PreviewSiteWordPressSearchReplaceResponse200MatchesItem]):
    """

    total: int
    matches: list[PreviewSiteWordPressSearchReplaceResponse200MatchesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        matches = []
        for matches_item_data in self.matches:
            matches_item = matches_item_data.to_dict()
            matches.append(matches_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "matches": matches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.preview_site_word_press_search_replace_response_200_matches_item import (
            PreviewSiteWordPressSearchReplaceResponse200MatchesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        total = d.pop("total")

        matches = []
        _matches = d.pop("matches")
        for matches_item_data in _matches:
            matches_item = PreviewSiteWordPressSearchReplaceResponse200MatchesItem.from_dict(matches_item_data)

            matches.append(matches_item)

        preview_site_word_press_search_replace_response_200 = cls(
            total=total,
            matches=matches,
        )

        preview_site_word_press_search_replace_response_200.additional_properties = d
        return preview_site_word_press_search_replace_response_200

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
