from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_ads_conversion_setup_body_conversion_method import SetAdsConversionSetupBodyConversionMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdsConversionSetupBody")


@_attrs_define
class SetAdsConversionSetupBody:
    """
    Attributes:
        conversion_method (SetAdsConversionSetupBodyConversionMethod | Unset):
        ga4_property_id (str | Unset):
        ga4_key_events (list[str] | Unset):
        quiet_days (int | Unset):
    """

    conversion_method: SetAdsConversionSetupBodyConversionMethod | Unset = UNSET
    ga4_property_id: str | Unset = UNSET
    ga4_key_events: list[str] | Unset = UNSET
    quiet_days: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        conversion_method: str | Unset = UNSET
        if not isinstance(self.conversion_method, Unset):
            conversion_method = self.conversion_method.value

        ga4_property_id = self.ga4_property_id

        ga4_key_events: list[str] | Unset = UNSET
        if not isinstance(self.ga4_key_events, Unset):
            ga4_key_events = self.ga4_key_events

        quiet_days = self.quiet_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if conversion_method is not UNSET:
            field_dict["conversion_method"] = conversion_method
        if ga4_property_id is not UNSET:
            field_dict["ga4_property_id"] = ga4_property_id
        if ga4_key_events is not UNSET:
            field_dict["ga4_key_events"] = ga4_key_events
        if quiet_days is not UNSET:
            field_dict["quiet_days"] = quiet_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _conversion_method = d.pop("conversion_method", UNSET)
        conversion_method: SetAdsConversionSetupBodyConversionMethod | Unset
        if isinstance(_conversion_method, Unset):
            conversion_method = UNSET
        else:
            conversion_method = SetAdsConversionSetupBodyConversionMethod(_conversion_method)

        ga4_property_id = d.pop("ga4_property_id", UNSET)

        ga4_key_events = cast(list[str], d.pop("ga4_key_events", UNSET))

        quiet_days = d.pop("quiet_days", UNSET)

        set_ads_conversion_setup_body = cls(
            conversion_method=conversion_method,
            ga4_property_id=ga4_property_id,
            ga4_key_events=ga4_key_events,
            quiet_days=quiet_days,
        )

        set_ads_conversion_setup_body.additional_properties = d
        return set_ads_conversion_setup_body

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
