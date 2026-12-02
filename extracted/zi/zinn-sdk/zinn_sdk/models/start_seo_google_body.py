from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_seo_google_body_features_item import StartSeoGoogleBodyFeaturesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="StartSeoGoogleBody")


@_attrs_define
class StartSeoGoogleBody:
    """
    Attributes:
        return_url (str):
        features (list[StartSeoGoogleBodyFeaturesItem] | Unset):
    """

    return_url: str
    features: list[StartSeoGoogleBodyFeaturesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return_url = self.return_url

        features: list[str] | Unset = UNSET
        if not isinstance(self.features, Unset):
            features = []
            for features_item_data in self.features:
                features_item = features_item_data.value
                features.append(features_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "return_url": return_url,
            }
        )
        if features is not UNSET:
            field_dict["features"] = features

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        return_url = d.pop("return_url")

        _features = d.pop("features", UNSET)
        features: list[StartSeoGoogleBodyFeaturesItem] | Unset = UNSET
        if _features is not UNSET:
            features = []
            for features_item_data in _features:
                features_item = StartSeoGoogleBodyFeaturesItem(features_item_data)

                features.append(features_item)

        start_seo_google_body = cls(
            return_url=return_url,
            features=features,
        )

        start_seo_google_body.additional_properties = d
        return start_seo_google_body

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
