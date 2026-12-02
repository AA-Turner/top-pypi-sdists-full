from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_site_tag_consent_default import AdsSiteTagConsentDefault
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_site_tag_google_labels import AdsSiteTagGoogleLabels
    from ..models.ads_site_tag_install import AdsSiteTagInstall
    from ..models.ads_site_tag_served import AdsSiteTagServed
    from ..models.ads_site_tag_shield import AdsSiteTagShield


T = TypeVar("T", bound="AdsSiteTag")


@_attrs_define
class AdsSiteTag:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        site_host (str):
        public_key (str): Public (it is in the page source); never an API credential.
        google_ads_id (str):
        ga4_id (str):
        google_labels (AdsSiteTagGoogleLabels):
        microsoft_uet_id (str):
        meta_pixel_id (str):
        consent_default (AdsSiteTagConsentDefault):
        wait_for_update_ms (int):
        keep_click_ids (bool):
        enabled (bool):
        version (int):
        updated_at (datetime.datetime | None):
        install (AdsSiteTagInstall):
        served (AdsSiteTagServed | Unset): za-126: the ids this site actually serves — its own, else the organisation's
            tracking hub's.
        shield (AdsSiteTagShield | Unset): What the click shield has seen through this tag (SHIELDTAG,
            docs/1006.d/features/za-316-shieldtag.md): when the last paid-click landing beacon arrived and the clicks scored
            from it in 30 days. Set on the list and the single read; the tag protects a site we do not host as soon as it is
            installed and the organisation has the shield.
    """

    id: UUID
    org_id: UUID
    site_host: str
    public_key: str
    google_ads_id: str
    ga4_id: str
    google_labels: AdsSiteTagGoogleLabels
    microsoft_uet_id: str
    meta_pixel_id: str
    consent_default: AdsSiteTagConsentDefault
    wait_for_update_ms: int
    keep_click_ids: bool
    enabled: bool
    version: int
    updated_at: datetime.datetime | None
    install: AdsSiteTagInstall
    served: AdsSiteTagServed | Unset = UNSET
    shield: AdsSiteTagShield | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        site_host = self.site_host

        public_key = self.public_key

        google_ads_id = self.google_ads_id

        ga4_id = self.ga4_id

        google_labels = self.google_labels.to_dict()

        microsoft_uet_id = self.microsoft_uet_id

        meta_pixel_id = self.meta_pixel_id

        consent_default = self.consent_default.value

        wait_for_update_ms = self.wait_for_update_ms

        keep_click_ids = self.keep_click_ids

        enabled = self.enabled

        version = self.version

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        install = self.install.to_dict()

        served: dict[str, Any] | Unset = UNSET
        if not isinstance(self.served, Unset):
            served = self.served.to_dict()

        shield: dict[str, Any] | Unset = UNSET
        if not isinstance(self.shield, Unset):
            shield = self.shield.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "site_host": site_host,
                "public_key": public_key,
                "google_ads_id": google_ads_id,
                "ga4_id": ga4_id,
                "google_labels": google_labels,
                "microsoft_uet_id": microsoft_uet_id,
                "meta_pixel_id": meta_pixel_id,
                "consent_default": consent_default,
                "wait_for_update_ms": wait_for_update_ms,
                "keep_click_ids": keep_click_ids,
                "enabled": enabled,
                "version": version,
                "updated_at": updated_at,
                "install": install,
            }
        )
        if served is not UNSET:
            field_dict["served"] = served
        if shield is not UNSET:
            field_dict["shield"] = shield

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_site_tag_google_labels import AdsSiteTagGoogleLabels  # noqa: PLC0415
        from ..models.ads_site_tag_install import AdsSiteTagInstall  # noqa: PLC0415
        from ..models.ads_site_tag_served import AdsSiteTagServed  # noqa: PLC0415
        from ..models.ads_site_tag_shield import AdsSiteTagShield  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        site_host = d.pop("site_host")

        public_key = d.pop("public_key")

        google_ads_id = d.pop("google_ads_id")

        ga4_id = d.pop("ga4_id")

        google_labels = AdsSiteTagGoogleLabels.from_dict(d.pop("google_labels"))

        microsoft_uet_id = d.pop("microsoft_uet_id")

        meta_pixel_id = d.pop("meta_pixel_id")

        consent_default = AdsSiteTagConsentDefault(d.pop("consent_default"))

        wait_for_update_ms = d.pop("wait_for_update_ms")

        keep_click_ids = d.pop("keep_click_ids")

        enabled = d.pop("enabled")

        version = d.pop("version")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        install = AdsSiteTagInstall.from_dict(d.pop("install"))

        _served = d.pop("served", UNSET)
        served: AdsSiteTagServed | Unset
        if isinstance(_served, Unset):
            served = UNSET
        else:
            served = AdsSiteTagServed.from_dict(_served)

        _shield = d.pop("shield", UNSET)
        shield: AdsSiteTagShield | Unset
        if isinstance(_shield, Unset):
            shield = UNSET
        else:
            shield = AdsSiteTagShield.from_dict(_shield)

        ads_site_tag = cls(
            id=id,
            org_id=org_id,
            site_host=site_host,
            public_key=public_key,
            google_ads_id=google_ads_id,
            ga4_id=ga4_id,
            google_labels=google_labels,
            microsoft_uet_id=microsoft_uet_id,
            meta_pixel_id=meta_pixel_id,
            consent_default=consent_default,
            wait_for_update_ms=wait_for_update_ms,
            keep_click_ids=keep_click_ids,
            enabled=enabled,
            version=version,
            updated_at=updated_at,
            install=install,
            served=served,
            shield=shield,
        )

        ads_site_tag.additional_properties = d
        return ads_site_tag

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
