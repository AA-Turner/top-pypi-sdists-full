from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_seo_settings_update_cadence import SiteSeoSettingsUpdateCadence
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteSeoSettingsUpdate")


@_attrs_define
class SiteSeoSettingsUpdate:
    """
    Attributes:
        cadence (SiteSeoSettingsUpdateCadence | Unset):
        providers (list[str] | Unset):
        visible_metrics (list[str] | Unset):
        paused (bool | Unset):
    """

    cadence: SiteSeoSettingsUpdateCadence | Unset = UNSET
    providers: list[str] | Unset = UNSET
    visible_metrics: list[str] | Unset = UNSET
    paused: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cadence: str | Unset = UNSET
        if not isinstance(self.cadence, Unset):
            cadence = self.cadence.value

        providers: list[str] | Unset = UNSET
        if not isinstance(self.providers, Unset):
            providers = self.providers

        visible_metrics: list[str] | Unset = UNSET
        if not isinstance(self.visible_metrics, Unset):
            visible_metrics = self.visible_metrics

        paused = self.paused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cadence is not UNSET:
            field_dict["cadence"] = cadence
        if providers is not UNSET:
            field_dict["providers"] = providers
        if visible_metrics is not UNSET:
            field_dict["visible_metrics"] = visible_metrics
        if paused is not UNSET:
            field_dict["paused"] = paused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _cadence = d.pop("cadence", UNSET)
        cadence: SiteSeoSettingsUpdateCadence | Unset
        if isinstance(_cadence, Unset):
            cadence = UNSET
        else:
            cadence = SiteSeoSettingsUpdateCadence(_cadence)

        providers = cast(list[str], d.pop("providers", UNSET))

        visible_metrics = cast(list[str], d.pop("visible_metrics", UNSET))

        paused = d.pop("paused", UNSET)

        site_seo_settings_update = cls(
            cadence=cadence,
            providers=providers,
            visible_metrics=visible_metrics,
            paused=paused,
        )

        site_seo_settings_update.additional_properties = d
        return site_seo_settings_update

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
