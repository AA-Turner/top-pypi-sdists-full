from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_tracking_hub_server_sends_additional_property import AdsTrackingHubServerSendsAdditionalProperty


T = TypeVar("T", bound="AdsTrackingHubServerSends")


@_attrs_define
class AdsTrackingHubServerSends:
    """Key kind -> what that key really sent (docs/1006 §122), computed from the per-outcome delivery receipts. Only
    outcomes whose source reported ad_user_data consent GRANTED are sent, with the hashed e-mail only.

    """

    additional_properties: dict[str, AdsTrackingHubServerSendsAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_hub_server_sends_additional_property import (
            AdsTrackingHubServerSendsAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        ads_tracking_hub_server_sends = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = AdsTrackingHubServerSendsAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        ads_tracking_hub_server_sends.additional_properties = additional_properties
        return ads_tracking_hub_server_sends

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> AdsTrackingHubServerSendsAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: AdsTrackingHubServerSendsAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
