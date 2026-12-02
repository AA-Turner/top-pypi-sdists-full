from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_site_tag_settings_consent_default import AdsSiteTagSettingsConsentDefault
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_site_tag_settings_google_labels import AdsSiteTagSettingsGoogleLabels


T = TypeVar("T", bound="AdsSiteTagCreate")


@_attrs_define
class AdsSiteTagCreate:
    """
    Attributes:
        site_host (str):  Example: shop.example.com.
        google_ads_id (str | Unset): Google Ads tag id, AW- plus digits; empty for none. Example: AW-123456789.
        ga4_id (str | Unset): GA4 measurement id, G- plus letters/digits; empty for none.
        google_labels (AdsSiteTagSettingsGoogleLabels | Unset): Google Ads conversion label per outcome kind (purchase,
            trial, lead, signup, activation, retained7, retained30, upgrade, free_listing). An empty label removes the kind.
        microsoft_uet_id (str | Unset): Microsoft Advertising UET tag id (digits).
        meta_pixel_id (str | Unset): Meta pixel id (digits). Loaded only once ad consent is granted.
        consent_default (AdsSiteTagSettingsConsentDefault | Unset): Ad consent before the visitor's banner answers:
            denied in the EEA, UK and Switzerland (default), denied everywhere, or granted.
        wait_for_update_ms (int | Unset): How long Google's tags wait for the banner's answer.
        keep_click_ids (bool | Unset): Keep gclid, gbraid, wbraid, msclkid and fbclid in a first-party cookie for 90
            days, only after ad consent.
        enabled (bool | Unset):
        org_id (UUID | Unset): Required when you manage more than one organisation.
    """

    site_host: str
    google_ads_id: str | Unset = UNSET
    ga4_id: str | Unset = UNSET
    google_labels: AdsSiteTagSettingsGoogleLabels | Unset = UNSET
    microsoft_uet_id: str | Unset = UNSET
    meta_pixel_id: str | Unset = UNSET
    consent_default: AdsSiteTagSettingsConsentDefault | Unset = UNSET
    wait_for_update_ms: int | Unset = UNSET
    keep_click_ids: bool | Unset = UNSET
    enabled: bool | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_host = self.site_host

        google_ads_id = self.google_ads_id

        ga4_id = self.ga4_id

        google_labels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.google_labels, Unset):
            google_labels = self.google_labels.to_dict()

        microsoft_uet_id = self.microsoft_uet_id

        meta_pixel_id = self.meta_pixel_id

        consent_default: str | Unset = UNSET
        if not isinstance(self.consent_default, Unset):
            consent_default = self.consent_default.value

        wait_for_update_ms = self.wait_for_update_ms

        keep_click_ids = self.keep_click_ids

        enabled = self.enabled

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_host": site_host,
            }
        )
        if google_ads_id is not UNSET:
            field_dict["google_ads_id"] = google_ads_id
        if ga4_id is not UNSET:
            field_dict["ga4_id"] = ga4_id
        if google_labels is not UNSET:
            field_dict["google_labels"] = google_labels
        if microsoft_uet_id is not UNSET:
            field_dict["microsoft_uet_id"] = microsoft_uet_id
        if meta_pixel_id is not UNSET:
            field_dict["meta_pixel_id"] = meta_pixel_id
        if consent_default is not UNSET:
            field_dict["consent_default"] = consent_default
        if wait_for_update_ms is not UNSET:
            field_dict["wait_for_update_ms"] = wait_for_update_ms
        if keep_click_ids is not UNSET:
            field_dict["keep_click_ids"] = keep_click_ids
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_tag_settings_google_labels import AdsSiteTagSettingsGoogleLabels  # noqa: PLC0415

        d = dict(src_dict)
        site_host = d.pop("site_host")

        google_ads_id = d.pop("google_ads_id", UNSET)

        ga4_id = d.pop("ga4_id", UNSET)

        _google_labels = d.pop("google_labels", UNSET)
        google_labels: AdsSiteTagSettingsGoogleLabels | Unset
        if isinstance(_google_labels, Unset):
            google_labels = UNSET
        else:
            google_labels = AdsSiteTagSettingsGoogleLabels.from_dict(_google_labels)

        microsoft_uet_id = d.pop("microsoft_uet_id", UNSET)

        meta_pixel_id = d.pop("meta_pixel_id", UNSET)

        _consent_default = d.pop("consent_default", UNSET)
        consent_default: AdsSiteTagSettingsConsentDefault | Unset
        if isinstance(_consent_default, Unset):
            consent_default = UNSET
        else:
            consent_default = AdsSiteTagSettingsConsentDefault(_consent_default)

        wait_for_update_ms = d.pop("wait_for_update_ms", UNSET)

        keep_click_ids = d.pop("keep_click_ids", UNSET)

        enabled = d.pop("enabled", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        ads_site_tag_create = cls(
            site_host=site_host,
            google_ads_id=google_ads_id,
            ga4_id=ga4_id,
            google_labels=google_labels,
            microsoft_uet_id=microsoft_uet_id,
            meta_pixel_id=meta_pixel_id,
            consent_default=consent_default,
            wait_for_update_ms=wait_for_update_ms,
            keep_click_ids=keep_click_ids,
            enabled=enabled,
            org_id=org_id,
        )

        ads_site_tag_create.additional_properties = d
        return ads_site_tag_create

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
