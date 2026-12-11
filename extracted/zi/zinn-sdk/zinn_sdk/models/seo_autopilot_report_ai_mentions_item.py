from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_ai_mentions_item_engines_item import SeoAutopilotReportAiMentionsItemEnginesItem


T = TypeVar("T", bound="SeoAutopilotReportAiMentionsItem")


@_attrs_define
class SeoAutopilotReportAiMentionsItem:
    """
    Attributes:
        brand_id (UUID):
        domain (str):
        tracked (bool):
        checked_at (datetime.datetime | None):
        score (int | None):
        previous_score (int | None):
        engines (list[SeoAutopilotReportAiMentionsItemEnginesItem]):
    """

    brand_id: UUID
    domain: str
    tracked: bool
    checked_at: datetime.datetime | None
    score: int | None
    previous_score: int | None
    engines: list[SeoAutopilotReportAiMentionsItemEnginesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand_id = str(self.brand_id)

        domain = self.domain

        tracked = self.tracked

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        score: int | None
        score = self.score

        previous_score: int | None
        previous_score = self.previous_score

        engines = []
        for engines_item_data in self.engines:
            engines_item = engines_item_data.to_dict()
            engines.append(engines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_id": brand_id,
                "domain": domain,
                "tracked": tracked,
                "checked_at": checked_at,
                "score": score,
                "previous_score": previous_score,
                "engines": engines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_ai_mentions_item_engines_item import (
            SeoAutopilotReportAiMentionsItemEnginesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        brand_id = UUID(d.pop("brand_id"))

        domain = d.pop("domain")

        tracked = d.pop("tracked")

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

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

        engines = []
        _engines = d.pop("engines")
        for engines_item_data in _engines:
            engines_item = SeoAutopilotReportAiMentionsItemEnginesItem.from_dict(engines_item_data)

            engines.append(engines_item)

        seo_autopilot_report_ai_mentions_item = cls(
            brand_id=brand_id,
            domain=domain,
            tracked=tracked,
            checked_at=checked_at,
            score=score,
            previous_score=previous_score,
            engines=engines,
        )

        seo_autopilot_report_ai_mentions_item.additional_properties = d
        return seo_autopilot_report_ai_mentions_item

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
