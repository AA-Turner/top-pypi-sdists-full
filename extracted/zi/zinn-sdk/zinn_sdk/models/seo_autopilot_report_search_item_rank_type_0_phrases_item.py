from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotReportSearchItemRankType0PhrasesItem")


@_attrs_define
class SeoAutopilotReportSearchItemRankType0PhrasesItem:
    """
    Attributes:
        phrase (str):
        position (int | None):
        previous_position (int | None):
        change (int | None):
        url (None | str):
    """

    phrase: str
    position: int | None
    previous_position: int | None
    change: int | None
    url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        position: int | None
        position = self.position

        previous_position: int | None
        previous_position = self.previous_position

        change: int | None
        change = self.change

        url: None | str
        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
                "position": position,
                "previous_position": previous_position,
                "change": change,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        def _parse_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        position = _parse_position(d.pop("position"))

        def _parse_previous_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        previous_position = _parse_previous_position(d.pop("previous_position"))

        def _parse_change(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        change = _parse_change(d.pop("change"))

        def _parse_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        url = _parse_url(d.pop("url"))

        seo_autopilot_report_search_item_rank_type_0_phrases_item = cls(
            phrase=phrase,
            position=position,
            previous_position=previous_position,
            change=change,
            url=url,
        )

        seo_autopilot_report_search_item_rank_type_0_phrases_item.additional_properties = d
        return seo_autopilot_report_search_item_rank_type_0_phrases_item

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
