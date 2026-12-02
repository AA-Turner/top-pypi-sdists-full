from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_seo_settings_cadence import SiteSeoSettingsCadence
from ..models.site_seo_settings_funding import SiteSeoSettingsFunding
from ..models.site_seo_settings_reason import SiteSeoSettingsReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteSeoSettings")


@_attrs_define
class SiteSeoSettings:
    """
    Attributes:
        cadence (SiteSeoSettingsCadence): How often this site is checked. Checks may not run more often than every 12
            hours.
        providers (list[str]): Which providers to ask, by name. Empty means "whichever of my connected keys can answer",
            which is the sensible setting for an account with one key.
        visible_metrics (list[str]): Which metrics to render for this site. Empty means show everything available. A
            display choice only — hidden metrics are still measured and their history kept.
        available_metrics (list[str]): Every metric the currently-funded provider can supply for this site. The set a
            client should offer as toggles; a metric outside it cannot be shown however it is configured, because no
            connected provider produces it.
        paused (bool): When true nothing is checked and nothing is spent. History is kept, and settings are restored
            untouched when it is switched back on.
        funding (SiteSeoSettingsFunding): Who pays for this site's checks. `own_key` — your own connected key and your
            own quota, free here. `platform` — Zinn®'s accounts, under your plan or add-on. `none` — nothing can run; see
            `reason`.
        vendor (str | Unset): The provider actually serving this site, when one is.
        reason (SiteSeoSettingsReason | Unset): Why no check can run, when `funding` is `none`. `own_key_unusable` means
            a key is stored but could not be used — usually revoked or out of quota at the provider, and Zinn® deliberately
            does **not** silently fall back to its own paid data in that case.
    """

    cadence: SiteSeoSettingsCadence
    providers: list[str]
    visible_metrics: list[str]
    available_metrics: list[str]
    paused: bool
    funding: SiteSeoSettingsFunding
    vendor: str | Unset = UNSET
    reason: SiteSeoSettingsReason | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cadence = self.cadence.value

        providers = self.providers

        visible_metrics = self.visible_metrics

        available_metrics = self.available_metrics

        paused = self.paused

        funding = self.funding.value

        vendor = self.vendor

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cadence": cadence,
                "providers": providers,
                "visible_metrics": visible_metrics,
                "available_metrics": available_metrics,
                "paused": paused,
                "funding": funding,
            }
        )
        if vendor is not UNSET:
            field_dict["vendor"] = vendor
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cadence = SiteSeoSettingsCadence(d.pop("cadence"))

        providers = cast(list[str], d.pop("providers"))

        visible_metrics = cast(list[str], d.pop("visible_metrics"))

        available_metrics = cast(list[str], d.pop("available_metrics"))

        paused = d.pop("paused")

        funding = SiteSeoSettingsFunding(d.pop("funding"))

        vendor = d.pop("vendor", UNSET)

        _reason = d.pop("reason", UNSET)
        reason: SiteSeoSettingsReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = SiteSeoSettingsReason(_reason)

        site_seo_settings = cls(
            cadence=cadence,
            providers=providers,
            visible_metrics=visible_metrics,
            available_metrics=available_metrics,
            paused=paused,
            funding=funding,
            vendor=vendor,
            reason=reason,
        )

        site_seo_settings.additional_properties = d
        return site_seo_settings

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
