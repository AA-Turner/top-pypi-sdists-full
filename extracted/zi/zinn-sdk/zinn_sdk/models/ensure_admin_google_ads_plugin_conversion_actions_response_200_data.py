from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_google_ads import AdminGoogleAds
    from ..models.ensure_admin_google_ads_plugin_conversion_actions_response_200_data_actions import (
        EnsureAdminGoogleAdsPluginConversionActionsResponse200DataActions,
    )


T = TypeVar("T", bound="EnsureAdminGoogleAdsPluginConversionActionsResponse200Data")


@_attrs_define
class EnsureAdminGoogleAdsPluginConversionActionsResponse200Data:
    """
    Attributes:
        actions (EnsureAdminGoogleAdsPluginConversionActionsResponse200DataActions):
        connection (AdminGoogleAds):
    """

    actions: EnsureAdminGoogleAdsPluginConversionActionsResponse200DataActions
    connection: AdminGoogleAds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        actions = self.actions.to_dict()

        connection = self.connection.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "actions": actions,
                "connection": connection,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads import AdminGoogleAds  # noqa: PLC0415
        from ..models.ensure_admin_google_ads_plugin_conversion_actions_response_200_data_actions import (
            EnsureAdminGoogleAdsPluginConversionActionsResponse200DataActions,  # noqa: PLC0415
        )

        d = dict(src_dict)
        actions = EnsureAdminGoogleAdsPluginConversionActionsResponse200DataActions.from_dict(d.pop("actions"))

        connection = AdminGoogleAds.from_dict(d.pop("connection"))

        ensure_admin_google_ads_plugin_conversion_actions_response_200_data = cls(
            actions=actions,
            connection=connection,
        )

        ensure_admin_google_ads_plugin_conversion_actions_response_200_data.additional_properties = d
        return ensure_admin_google_ads_plugin_conversion_actions_response_200_data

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
