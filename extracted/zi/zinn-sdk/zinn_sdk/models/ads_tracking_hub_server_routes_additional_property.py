from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_hub_server_routes_additional_property_route import (
    AdsTrackingHubServerRoutesAdditionalPropertyRoute,
)

T = TypeVar("T", bound="AdsTrackingHubServerRoutesAdditionalProperty")


@_attrs_define
class AdsTrackingHubServerRoutesAdditionalProperty:
    """
    Attributes:
        route (AdsTrackingHubServerRoutesAdditionalPropertyRoute): key = a key in Vault that sends; stored = a key in
            Vault that cannot send yet (server_sends says why).
        key_kind (None | str):
        connected_provider (None | str):
    """

    route: AdsTrackingHubServerRoutesAdditionalPropertyRoute
    key_kind: None | str
    connected_provider: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        route = self.route.value

        key_kind: None | str
        key_kind = self.key_kind

        connected_provider: None | str
        connected_provider = self.connected_provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "route": route,
                "key_kind": key_kind,
                "connected_provider": connected_provider,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        route = AdsTrackingHubServerRoutesAdditionalPropertyRoute(d.pop("route"))

        def _parse_key_kind(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        key_kind = _parse_key_kind(d.pop("key_kind"))

        def _parse_connected_provider(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        connected_provider = _parse_connected_provider(d.pop("connected_provider"))

        ads_tracking_hub_server_routes_additional_property = cls(
            route=route,
            key_kind=key_kind,
            connected_provider=connected_provider,
        )

        ads_tracking_hub_server_routes_additional_property.additional_properties = d
        return ads_tracking_hub_server_routes_additional_property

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
