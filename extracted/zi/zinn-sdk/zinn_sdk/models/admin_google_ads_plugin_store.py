from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_google_ads_plugin_store_ads import AdminGoogleAdsPluginStoreAds
    from ..models.admin_google_ads_plugin_store_ga_4 import AdminGoogleAdsPluginStoreGa4


T = TypeVar("T", bound="AdminGoogleAdsPluginStore")


@_attrs_define
class AdminGoogleAdsPluginStore:
    """docs/1002 — the plugin-store feed's conversions by outcome per destination (`pending`, `sent`, `test`, `skipped`,
    `failed`) for Google Ads and GA4.

        Attributes:
            ads (AdminGoogleAdsPluginStoreAds):
            ga4 (AdminGoogleAdsPluginStoreGa4):
    """

    ads: AdminGoogleAdsPluginStoreAds
    ga4: AdminGoogleAdsPluginStoreGa4
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ads = self.ads.to_dict()

        ga4 = self.ga4.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ads": ads,
                "ga4": ga4,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads_plugin_store_ads import AdminGoogleAdsPluginStoreAds  # noqa: PLC0415
        from ..models.admin_google_ads_plugin_store_ga_4 import AdminGoogleAdsPluginStoreGa4  # noqa: PLC0415

        d = dict(src_dict)
        ads = AdminGoogleAdsPluginStoreAds.from_dict(d.pop("ads"))

        ga4 = AdminGoogleAdsPluginStoreGa4.from_dict(d.pop("ga4"))

        admin_google_ads_plugin_store = cls(
            ads=ads,
            ga4=ga4,
        )

        admin_google_ads_plugin_store.additional_properties = d
        return admin_google_ads_plugin_store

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
