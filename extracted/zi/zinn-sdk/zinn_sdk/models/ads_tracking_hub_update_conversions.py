from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_tracking_hub_update_conversions_additional_property import (
        AdsTrackingHubUpdateConversionsAdditionalProperty,
    )


T = TypeVar("T", bound="AdsTrackingHubUpdateConversions")


@_attrs_define
class AdsTrackingHubUpdateConversions:
    """Network -> {outcome kind: conversion id}. A LinkedIn conversion id is numeric and an X event id is tw-PIXEL-EVENT
    (for example tw-o1abc-o1xyz); any other shape for those two is refused (badConversion), since the page could never
    fire it.

    """

    additional_properties: dict[str, AdsTrackingHubUpdateConversionsAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_hub_update_conversions_additional_property import (
            AdsTrackingHubUpdateConversionsAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        ads_tracking_hub_update_conversions = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = AdsTrackingHubUpdateConversionsAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        ads_tracking_hub_update_conversions.additional_properties = additional_properties
        return ads_tracking_hub_update_conversions

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> AdsTrackingHubUpdateConversionsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: AdsTrackingHubUpdateConversionsAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
