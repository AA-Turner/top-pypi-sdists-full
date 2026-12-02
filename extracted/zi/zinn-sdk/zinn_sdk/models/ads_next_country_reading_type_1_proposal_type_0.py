from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsNextCountryReadingType1ProposalType0")


@_attrs_define
class AdsNextCountryReadingType1ProposalType0:
    """
    Attributes:
        change_id (UUID | Unset):
        country (str | Unset):
        campaign (str | Unset):
        budget_micros (int | Unset):
        keywords (int | Unset):
        collisions_dropped (int | Unset):
        approve_only (bool | Unset):
    """

    change_id: UUID | Unset = UNSET
    country: str | Unset = UNSET
    campaign: str | Unset = UNSET
    budget_micros: int | Unset = UNSET
    keywords: int | Unset = UNSET
    collisions_dropped: int | Unset = UNSET
    approve_only: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        change_id: str | Unset = UNSET
        if not isinstance(self.change_id, Unset):
            change_id = str(self.change_id)

        country = self.country

        campaign = self.campaign

        budget_micros = self.budget_micros

        keywords = self.keywords

        collisions_dropped = self.collisions_dropped

        approve_only = self.approve_only

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if change_id is not UNSET:
            field_dict["change_id"] = change_id
        if country is not UNSET:
            field_dict["country"] = country
        if campaign is not UNSET:
            field_dict["campaign"] = campaign
        if budget_micros is not UNSET:
            field_dict["budget_micros"] = budget_micros
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if collisions_dropped is not UNSET:
            field_dict["collisions_dropped"] = collisions_dropped
        if approve_only is not UNSET:
            field_dict["approve_only"] = approve_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _change_id = d.pop("change_id", UNSET)
        change_id: UUID | Unset
        if isinstance(_change_id, Unset):
            change_id = UNSET
        else:
            change_id = UUID(_change_id)

        country = d.pop("country", UNSET)

        campaign = d.pop("campaign", UNSET)

        budget_micros = d.pop("budget_micros", UNSET)

        keywords = d.pop("keywords", UNSET)

        collisions_dropped = d.pop("collisions_dropped", UNSET)

        approve_only = d.pop("approve_only", UNSET)

        ads_next_country_reading_type_1_proposal_type_0 = cls(
            change_id=change_id,
            country=country,
            campaign=campaign,
            budget_micros=budget_micros,
            keywords=keywords,
            collisions_dropped=collisions_dropped,
            approve_only=approve_only,
        )

        ads_next_country_reading_type_1_proposal_type_0.additional_properties = d
        return ads_next_country_reading_type_1_proposal_type_0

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
