from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_search_item_rank_type_0_phrases_item import (
        SeoAutopilotReportSearchItemRankType0PhrasesItem,
    )


T = TypeVar("T", bound="SeoAutopilotReportSearchItemRankType0")


@_attrs_define
class SeoAutopilotReportSearchItemRankType0:
    """
    Attributes:
        checked_at (datetime.datetime):
        phrases_tracked (int):
        ranking (int):
        top_three (int):
        page_one (int):
        average_position (float | None):
        previous_average_position (float | None):
        improved (int):
        declined (int):
        phrases (list[SeoAutopilotReportSearchItemRankType0PhrasesItem]):
    """

    checked_at: datetime.datetime
    phrases_tracked: int
    ranking: int
    top_three: int
    page_one: int
    average_position: float | None
    previous_average_position: float | None
    improved: int
    declined: int
    phrases: list[SeoAutopilotReportSearchItemRankType0PhrasesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked_at = self.checked_at.isoformat()

        phrases_tracked = self.phrases_tracked

        ranking = self.ranking

        top_three = self.top_three

        page_one = self.page_one

        average_position: float | None
        average_position = self.average_position

        previous_average_position: float | None
        previous_average_position = self.previous_average_position

        improved = self.improved

        declined = self.declined

        phrases = []
        for phrases_item_data in self.phrases:
            phrases_item = phrases_item_data.to_dict()
            phrases.append(phrases_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checked_at": checked_at,
                "phrases_tracked": phrases_tracked,
                "ranking": ranking,
                "top_three": top_three,
                "page_one": page_one,
                "average_position": average_position,
                "previous_average_position": previous_average_position,
                "improved": improved,
                "declined": declined,
                "phrases": phrases,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_search_item_rank_type_0_phrases_item import (
            SeoAutopilotReportSearchItemRankType0PhrasesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        phrases_tracked = d.pop("phrases_tracked")

        ranking = d.pop("ranking")

        top_three = d.pop("top_three")

        page_one = d.pop("page_one")

        def _parse_average_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        average_position = _parse_average_position(d.pop("average_position"))

        def _parse_previous_average_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        previous_average_position = _parse_previous_average_position(d.pop("previous_average_position"))

        improved = d.pop("improved")

        declined = d.pop("declined")

        phrases = []
        _phrases = d.pop("phrases")
        for phrases_item_data in _phrases:
            phrases_item = SeoAutopilotReportSearchItemRankType0PhrasesItem.from_dict(phrases_item_data)

            phrases.append(phrases_item)

        seo_autopilot_report_search_item_rank_type_0 = cls(
            checked_at=checked_at,
            phrases_tracked=phrases_tracked,
            ranking=ranking,
            top_three=top_three,
            page_one=page_one,
            average_position=average_position,
            previous_average_position=previous_average_position,
            improved=improved,
            declined=declined,
            phrases=phrases,
        )

        seo_autopilot_report_search_item_rank_type_0.additional_properties = d
        return seo_autopilot_report_search_item_rank_type_0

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
