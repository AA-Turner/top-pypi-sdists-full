from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ai_max_waste_terms_item_match_source import AdsAiMaxWasteTermsItemMatchSource

T = TypeVar("T", bound="AdsAiMaxWasteTermsItem")


@_attrs_define
class AdsAiMaxWasteTermsItem:
    """
    Attributes:
        finding_id (UUID):
        term (str):
        campaign (str):
        match_source (AdsAiMaxWasteTermsItemMatchSource):
        clicks (int):
        cost_micros (int):
        status (str):
        blocked_by_collision (bool): The collision replay refused it.
    """

    finding_id: UUID
    term: str
    campaign: str
    match_source: AdsAiMaxWasteTermsItemMatchSource
    clicks: int
    cost_micros: int
    status: str
    blocked_by_collision: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        finding_id = str(self.finding_id)

        term = self.term

        campaign = self.campaign

        match_source = self.match_source.value

        clicks = self.clicks

        cost_micros = self.cost_micros

        status = self.status

        blocked_by_collision = self.blocked_by_collision

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "finding_id": finding_id,
                "term": term,
                "campaign": campaign,
                "match_source": match_source,
                "clicks": clicks,
                "cost_micros": cost_micros,
                "status": status,
                "blocked_by_collision": blocked_by_collision,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        finding_id = UUID(d.pop("finding_id"))

        term = d.pop("term")

        campaign = d.pop("campaign")

        match_source = AdsAiMaxWasteTermsItemMatchSource(d.pop("match_source"))

        clicks = d.pop("clicks")

        cost_micros = d.pop("cost_micros")

        status = d.pop("status")

        blocked_by_collision = d.pop("blocked_by_collision")

        ads_ai_max_waste_terms_item = cls(
            finding_id=finding_id,
            term=term,
            campaign=campaign,
            match_source=match_source,
            clicks=clicks,
            cost_micros=cost_micros,
            status=status,
            blocked_by_collision=blocked_by_collision,
        )

        ads_ai_max_waste_terms_item.additional_properties = d
        return ads_ai_max_waste_terms_item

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
