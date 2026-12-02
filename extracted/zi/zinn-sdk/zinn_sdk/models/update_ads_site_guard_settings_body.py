from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsSiteGuardSettingsBody")


@_attrs_define
class UpdateAdsSiteGuardSettingsBody:
    """
    Attributes:
        auto (bool | Unset):
        down_minutes (int | Unset):
        slow_ms (int | Unset):
        recovery_minutes (int | Unset):
        reset (bool | Unset):
    """

    auto: bool | Unset = UNSET
    down_minutes: int | Unset = UNSET
    slow_ms: int | Unset = UNSET
    recovery_minutes: int | Unset = UNSET
    reset: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        auto = self.auto

        down_minutes = self.down_minutes

        slow_ms = self.slow_ms

        recovery_minutes = self.recovery_minutes

        reset = self.reset

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if auto is not UNSET:
            field_dict["auto"] = auto
        if down_minutes is not UNSET:
            field_dict["down_minutes"] = down_minutes
        if slow_ms is not UNSET:
            field_dict["slow_ms"] = slow_ms
        if recovery_minutes is not UNSET:
            field_dict["recovery_minutes"] = recovery_minutes
        if reset is not UNSET:
            field_dict["reset"] = reset

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto = d.pop("auto", UNSET)

        down_minutes = d.pop("down_minutes", UNSET)

        slow_ms = d.pop("slow_ms", UNSET)

        recovery_minutes = d.pop("recovery_minutes", UNSET)

        reset = d.pop("reset", UNSET)

        update_ads_site_guard_settings_body = cls(
            auto=auto,
            down_minutes=down_minutes,
            slow_ms=slow_ms,
            recovery_minutes=recovery_minutes,
            reset=reset,
        )

        return update_ads_site_guard_settings_body
