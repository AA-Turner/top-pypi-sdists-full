from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotReportAiMentionsItemEnginesItem")


@_attrs_define
class SeoAutopilotReportAiMentionsItemEnginesItem:
    """
    Attributes:
        engine (str):
        asked (int):
        mentioned (int):
        linked (int):
    """

    engine: str
    asked: int
    mentioned: int
    linked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        engine = self.engine

        asked = self.asked

        mentioned = self.mentioned

        linked = self.linked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "engine": engine,
                "asked": asked,
                "mentioned": mentioned,
                "linked": linked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        engine = d.pop("engine")

        asked = d.pop("asked")

        mentioned = d.pop("mentioned")

        linked = d.pop("linked")

        seo_autopilot_report_ai_mentions_item_engines_item = cls(
            engine=engine,
            asked=asked,
            mentioned=mentioned,
            linked=linked,
        )

        seo_autopilot_report_ai_mentions_item_engines_item.additional_properties = d
        return seo_autopilot_report_ai_mentions_item_engines_item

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
