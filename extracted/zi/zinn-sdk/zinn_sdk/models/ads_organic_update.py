from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.ads_organic_update_organic_saver_action import AdsOrganicUpdateOrganicSaverAction
from ..models.ads_organic_update_organic_saver_mode import AdsOrganicUpdateOrganicSaverMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsOrganicUpdate")


@_attrs_define
class AdsOrganicUpdate:
    """Any of the thresholds, and/or the Search Console property (`site`).

    Attributes:
        site (str | Unset):
        organic_saver_mode (AdsOrganicUpdateOrganicSaverMode | Unset):
        organic_top_position (float | Unset):
        organic_min_clicks (int | Unset):
        organic_paid_min_clicks (int | Unset):
        organic_saver_action (AdsOrganicUpdateOrganicSaverAction | Unset):
        organic_lower_pct (int | Unset):
        organic_weak_position (float | Unset):
        organic_raise_pct (int | Unset):
        organic_cooldown_days (int | Unset):
    """

    site: str | Unset = UNSET
    organic_saver_mode: AdsOrganicUpdateOrganicSaverMode | Unset = UNSET
    organic_top_position: float | Unset = UNSET
    organic_min_clicks: int | Unset = UNSET
    organic_paid_min_clicks: int | Unset = UNSET
    organic_saver_action: AdsOrganicUpdateOrganicSaverAction | Unset = UNSET
    organic_lower_pct: int | Unset = UNSET
    organic_weak_position: float | Unset = UNSET
    organic_raise_pct: int | Unset = UNSET
    organic_cooldown_days: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        site = self.site

        organic_saver_mode: str | Unset = UNSET
        if not isinstance(self.organic_saver_mode, Unset):
            organic_saver_mode = self.organic_saver_mode.value

        organic_top_position = self.organic_top_position

        organic_min_clicks = self.organic_min_clicks

        organic_paid_min_clicks = self.organic_paid_min_clicks

        organic_saver_action: str | Unset = UNSET
        if not isinstance(self.organic_saver_action, Unset):
            organic_saver_action = self.organic_saver_action.value

        organic_lower_pct = self.organic_lower_pct

        organic_weak_position = self.organic_weak_position

        organic_raise_pct = self.organic_raise_pct

        organic_cooldown_days = self.organic_cooldown_days

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if site is not UNSET:
            field_dict["site"] = site
        if organic_saver_mode is not UNSET:
            field_dict["organic_saver_mode"] = organic_saver_mode
        if organic_top_position is not UNSET:
            field_dict["organic_top_position"] = organic_top_position
        if organic_min_clicks is not UNSET:
            field_dict["organic_min_clicks"] = organic_min_clicks
        if organic_paid_min_clicks is not UNSET:
            field_dict["organic_paid_min_clicks"] = organic_paid_min_clicks
        if organic_saver_action is not UNSET:
            field_dict["organic_saver_action"] = organic_saver_action
        if organic_lower_pct is not UNSET:
            field_dict["organic_lower_pct"] = organic_lower_pct
        if organic_weak_position is not UNSET:
            field_dict["organic_weak_position"] = organic_weak_position
        if organic_raise_pct is not UNSET:
            field_dict["organic_raise_pct"] = organic_raise_pct
        if organic_cooldown_days is not UNSET:
            field_dict["organic_cooldown_days"] = organic_cooldown_days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site = d.pop("site", UNSET)

        _organic_saver_mode = d.pop("organic_saver_mode", UNSET)
        organic_saver_mode: AdsOrganicUpdateOrganicSaverMode | Unset
        if isinstance(_organic_saver_mode, Unset):
            organic_saver_mode = UNSET
        else:
            organic_saver_mode = AdsOrganicUpdateOrganicSaverMode(_organic_saver_mode)

        organic_top_position = d.pop("organic_top_position", UNSET)

        organic_min_clicks = d.pop("organic_min_clicks", UNSET)

        organic_paid_min_clicks = d.pop("organic_paid_min_clicks", UNSET)

        _organic_saver_action = d.pop("organic_saver_action", UNSET)
        organic_saver_action: AdsOrganicUpdateOrganicSaverAction | Unset
        if isinstance(_organic_saver_action, Unset):
            organic_saver_action = UNSET
        else:
            organic_saver_action = AdsOrganicUpdateOrganicSaverAction(_organic_saver_action)

        organic_lower_pct = d.pop("organic_lower_pct", UNSET)

        organic_weak_position = d.pop("organic_weak_position", UNSET)

        organic_raise_pct = d.pop("organic_raise_pct", UNSET)

        organic_cooldown_days = d.pop("organic_cooldown_days", UNSET)

        ads_organic_update = cls(
            site=site,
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

        return ads_organic_update
