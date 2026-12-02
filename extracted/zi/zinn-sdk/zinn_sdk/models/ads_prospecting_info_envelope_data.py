from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_prospecting_info_envelope_data_intents_item import AdsProspectingInfoEnvelopeDataIntentsItem
from ..models.ads_prospecting_info_envelope_data_matches_item import AdsProspectingInfoEnvelopeDataMatchesItem

if TYPE_CHECKING:
    from ..models.ads_prospecting_info_envelope_data_business_types_item import (
        AdsProspectingInfoEnvelopeDataBusinessTypesItem,
    )


T = TypeVar("T", bound="AdsProspectingInfoEnvelopeData")


@_attrs_define
class AdsProspectingInfoEnvelopeData:
    """
    Attributes:
        intents (list[AdsProspectingInfoEnvelopeDataIntentsItem]):
        matches (list[AdsProspectingInfoEnvelopeDataMatchesItem]):
        business_types (list[AdsProspectingInfoEnvelopeDataBusinessTypesItem]):
        business_type (str):
        currency (str):
        recommended_budget_minor (int):
        pending (int):
    """

    intents: list[AdsProspectingInfoEnvelopeDataIntentsItem]
    matches: list[AdsProspectingInfoEnvelopeDataMatchesItem]
    business_types: list[AdsProspectingInfoEnvelopeDataBusinessTypesItem]
    business_type: str
    currency: str
    recommended_budget_minor: int
    pending: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        intents = []
        for intents_item_data in self.intents:
            intents_item = intents_item_data.value
            intents.append(intents_item)

        matches = []
        for matches_item_data in self.matches:
            matches_item = matches_item_data.value
            matches.append(matches_item)

        business_types = []
        for business_types_item_data in self.business_types:
            business_types_item = business_types_item_data.to_dict()
            business_types.append(business_types_item)

        business_type = self.business_type

        currency = self.currency

        recommended_budget_minor = self.recommended_budget_minor

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "intents": intents,
                "matches": matches,
                "business_types": business_types,
                "business_type": business_type,
                "currency": currency,
                "recommended_budget_minor": recommended_budget_minor,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_prospecting_info_envelope_data_business_types_item import (
            AdsProspectingInfoEnvelopeDataBusinessTypesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        intents = []
        _intents = d.pop("intents")
        for intents_item_data in _intents:
            intents_item = AdsProspectingInfoEnvelopeDataIntentsItem(intents_item_data)

            intents.append(intents_item)

        matches = []
        _matches = d.pop("matches")
        for matches_item_data in _matches:
            matches_item = AdsProspectingInfoEnvelopeDataMatchesItem(matches_item_data)

            matches.append(matches_item)

        business_types = []
        _business_types = d.pop("business_types")
        for business_types_item_data in _business_types:
            business_types_item = AdsProspectingInfoEnvelopeDataBusinessTypesItem.from_dict(business_types_item_data)

            business_types.append(business_types_item)

        business_type = d.pop("business_type")

        currency = d.pop("currency")

        recommended_budget_minor = d.pop("recommended_budget_minor")

        pending = d.pop("pending")

        ads_prospecting_info_envelope_data = cls(
            intents=intents,
            matches=matches,
            business_types=business_types,
            business_type=business_type,
            currency=currency,
            recommended_budget_minor=recommended_budget_minor,
            pending=pending,
        )

        ads_prospecting_info_envelope_data.additional_properties = d
        return ads_prospecting_info_envelope_data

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
