from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotReportSearchItemDomainScoreType0")


@_attrs_define
class SeoAutopilotReportSearchItemDomainScoreType0:
    """
    Attributes:
        checked_at (datetime.datetime):
        measured (bool):
        score (int | None):
        previous_score (int | None):
        organic_traffic (int | None):
        previous_organic_traffic (int | None):
        organic_keywords (int | None):
    """

    checked_at: datetime.datetime
    measured: bool
    score: int | None
    previous_score: int | None
    organic_traffic: int | None
    previous_organic_traffic: int | None
    organic_keywords: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked_at = self.checked_at.isoformat()

        measured = self.measured

        score: int | None
        score = self.score

        previous_score: int | None
        previous_score = self.previous_score

        organic_traffic: int | None
        organic_traffic = self.organic_traffic

        previous_organic_traffic: int | None
        previous_organic_traffic = self.previous_organic_traffic

        organic_keywords: int | None
        organic_keywords = self.organic_keywords

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checked_at": checked_at,
                "measured": measured,
                "score": score,
                "previous_score": previous_score,
                "organic_traffic": organic_traffic,
                "previous_organic_traffic": previous_organic_traffic,
                "organic_keywords": organic_keywords,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        measured = d.pop("measured")

        def _parse_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score = _parse_score(d.pop("score"))

        def _parse_previous_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        previous_score = _parse_previous_score(d.pop("previous_score"))

        def _parse_organic_traffic(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        organic_traffic = _parse_organic_traffic(d.pop("organic_traffic"))

        def _parse_previous_organic_traffic(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        previous_organic_traffic = _parse_previous_organic_traffic(d.pop("previous_organic_traffic"))

        def _parse_organic_keywords(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        organic_keywords = _parse_organic_keywords(d.pop("organic_keywords"))

        seo_autopilot_report_search_item_domain_score_type_0 = cls(
            checked_at=checked_at,
            measured=measured,
            score=score,
            previous_score=previous_score,
            organic_traffic=organic_traffic,
            previous_organic_traffic=previous_organic_traffic,
            organic_keywords=organic_keywords,
        )

        seo_autopilot_report_search_item_domain_score_type_0.additional_properties = d
        return seo_autopilot_report_search_item_domain_score_type_0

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
