from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_organic_settings_organic_saver_action import AdsOrganicSettingsOrganicSaverAction
from ..models.ads_organic_settings_organic_saver_mode import AdsOrganicSettingsOrganicSaverMode

T = TypeVar("T", bound="AdsOrganicSettings")


@_attrs_define
class AdsOrganicSettings:
    """The paid-vs-organic saver's thresholds (za-N3) — the customer's own values.

    Attributes:
        organic_saver_mode (AdsOrganicSettingsOrganicSaverMode):
        organic_top_position (float):
        organic_min_clicks (int):
        organic_paid_min_clicks (int):
        organic_saver_action (AdsOrganicSettingsOrganicSaverAction):
        organic_lower_pct (int):
        organic_weak_position (float):
        organic_raise_pct (int):
        organic_cooldown_days (int):
    """

    organic_saver_mode: AdsOrganicSettingsOrganicSaverMode
    organic_top_position: float
    organic_min_clicks: int
    organic_paid_min_clicks: int
    organic_saver_action: AdsOrganicSettingsOrganicSaverAction
    organic_lower_pct: int
    organic_weak_position: float
    organic_raise_pct: int
    organic_cooldown_days: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        organic_saver_mode = self.organic_saver_mode.value

        organic_top_position = self.organic_top_position

        organic_min_clicks = self.organic_min_clicks

        organic_paid_min_clicks = self.organic_paid_min_clicks

        organic_saver_action = self.organic_saver_action.value

        organic_lower_pct = self.organic_lower_pct

        organic_weak_position = self.organic_weak_position

        organic_raise_pct = self.organic_raise_pct

        organic_cooldown_days = self.organic_cooldown_days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "organic_saver_mode": organic_saver_mode,
                "organic_top_position": organic_top_position,
                "organic_min_clicks": organic_min_clicks,
                "organic_paid_min_clicks": organic_paid_min_clicks,
                "organic_saver_action": organic_saver_action,
                "organic_lower_pct": organic_lower_pct,
                "organic_weak_position": organic_weak_position,
                "organic_raise_pct": organic_raise_pct,
                "organic_cooldown_days": organic_cooldown_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        organic_saver_mode = AdsOrganicSettingsOrganicSaverMode(d.pop("organic_saver_mode"))

        organic_top_position = d.pop("organic_top_position")

        organic_min_clicks = d.pop("organic_min_clicks")

        organic_paid_min_clicks = d.pop("organic_paid_min_clicks")

        organic_saver_action = AdsOrganicSettingsOrganicSaverAction(d.pop("organic_saver_action"))

        organic_lower_pct = d.pop("organic_lower_pct")

        organic_weak_position = d.pop("organic_weak_position")

        organic_raise_pct = d.pop("organic_raise_pct")

        organic_cooldown_days = d.pop("organic_cooldown_days")

        ads_organic_settings = cls(
            organic_saver_mode=organic_saver_mode,
            organic_top_position=organic_top_position,
            organic_min_clicks=organic_min_clicks,
            organic_paid_min_clicks=organic_paid_min_clicks,
            organic_saver_action=organic_saver_action,
            organic_lower_pct=organic_lower_pct,
            organic_weak_position=organic_weak_position,
            organic_raise_pct=organic_raise_pct,
            organic_cooldown_days=organic_cooldown_days,
        )

        ads_organic_settings.additional_properties = d
        return ads_organic_settings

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
