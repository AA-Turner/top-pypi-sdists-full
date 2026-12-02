from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_candidate import CampaignSiteSourceCandidate


T = TypeVar("T", bound="DiscoverCampaignSiteSourcesResponse200")


@_attrs_define
class DiscoverCampaignSiteSourcesResponse200:
    """
    Attributes:
        candidates (list[CampaignSiteSourceCandidate]):
        suggestions (list[CampaignSiteSourceCandidate]):
        tables (int):
        ai_calls (int | Unset):
    """

    candidates: list[CampaignSiteSourceCandidate]
    suggestions: list[CampaignSiteSourceCandidate]
    tables: int
    ai_calls: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        candidates = []
        for candidates_item_data in self.candidates:
            candidates_item = candidates_item_data.to_dict()
            candidates.append(candidates_item)

        suggestions = []
        for suggestions_item_data in self.suggestions:
            suggestions_item = suggestions_item_data.to_dict()
            suggestions.append(suggestions_item)

        tables = self.tables

        ai_calls = self.ai_calls

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "candidates": candidates,
                "suggestions": suggestions,
                "tables": tables,
            }
        )
        if ai_calls is not UNSET:
            field_dict["ai_calls"] = ai_calls

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_candidate import CampaignSiteSourceCandidate  # noqa: PLC0415

        d = dict(src_dict)
        candidates = []
        _candidates = d.pop("candidates")
        for candidates_item_data in _candidates:
            candidates_item = CampaignSiteSourceCandidate.from_dict(candidates_item_data)

            candidates.append(candidates_item)

        suggestions = []
        _suggestions = d.pop("suggestions")
        for suggestions_item_data in _suggestions:
            suggestions_item = CampaignSiteSourceCandidate.from_dict(suggestions_item_data)

            suggestions.append(suggestions_item)

        tables = d.pop("tables")

        ai_calls = d.pop("ai_calls", UNSET)

        discover_campaign_site_sources_response_200 = cls(
            candidates=candidates,
            suggestions=suggestions,
            tables=tables,
            ai_calls=ai_calls,
        )

        discover_campaign_site_sources_response_200.additional_properties = d
        return discover_campaign_site_sources_response_200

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
