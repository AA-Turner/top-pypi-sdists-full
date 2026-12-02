from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListAdsTrackingActionsResponse200DataItem")


@_attrs_define
class ListAdsTrackingActionsResponse200DataItem:
    """
    Attributes:
        resource (str):
        name (str):
        status (str):
        primary (bool):
    """

    resource: str
    name: str
    status: str
    primary: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        resource = self.resource

        name = self.name

        status = self.status

        primary = self.primary

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "name": name,
                "status": status,
                "primary": primary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        resource = d.pop("resource")

        name = d.pop("name")

        status = d.pop("status")

        primary = d.pop("primary")

        list_ads_tracking_actions_response_200_data_item = cls(
            resource=resource,
            name=name,
            status=status,
            primary=primary,
        )

        list_ads_tracking_actions_response_200_data_item.additional_properties = d
        return list_ads_tracking_actions_response_200_data_item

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
