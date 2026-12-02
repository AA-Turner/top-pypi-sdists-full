from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.adoption_definitions import AdoptionDefinitions
    from ..models.adoption_estate import AdoptionEstate
    from ..models.adoption_feature import AdoptionFeature


T = TypeVar("T", bound="AdoptionSummary")


@_attrs_define
class AdoptionSummary:
    """
    Attributes:
        generated_at (datetime.datetime):
        estate (AdoptionEstate):
        definitions (AdoptionDefinitions): The rules the numbers were produced by, served WITH the numbers. A percentage
            whose definition lives in a wiki is one that gets quoted without it, and "active" is exactly the word two
            readers will assume differently.
        features (list[AdoptionFeature]):
    """

    generated_at: datetime.datetime
    estate: AdoptionEstate
    definitions: AdoptionDefinitions
    features: list[AdoptionFeature]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        generated_at = self.generated_at.isoformat()

        estate = self.estate.to_dict()

        definitions = self.definitions.to_dict()

        features = []
        for features_item_data in self.features:
            features_item = features_item_data.to_dict()
            features.append(features_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "generated_at": generated_at,
                "estate": estate,
                "definitions": definitions,
                "features": features,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.adoption_definitions import AdoptionDefinitions  # noqa: PLC0415
        from ..models.adoption_estate import AdoptionEstate  # noqa: PLC0415
        from ..models.adoption_feature import AdoptionFeature  # noqa: PLC0415

        d = dict(src_dict)
        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        estate = AdoptionEstate.from_dict(d.pop("estate"))

        definitions = AdoptionDefinitions.from_dict(d.pop("definitions"))

        features = []
        _features = d.pop("features")
        for features_item_data in _features:
            features_item = AdoptionFeature.from_dict(features_item_data)

            features.append(features_item)

        adoption_summary = cls(
            generated_at=generated_at,
            estate=estate,
            definitions=definitions,
            features=features,
        )

        adoption_summary.additional_properties = d
        return adoption_summary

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
