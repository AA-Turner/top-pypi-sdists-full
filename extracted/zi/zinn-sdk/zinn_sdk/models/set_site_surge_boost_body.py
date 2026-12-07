from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteSurgeBoostBody")


@_attrs_define
class SetSiteSurgeBoostBody:
    """
    Attributes:
        enabled (bool | Unset):
        level (int | Unset):
        monthly_cap_usd_cents (int | Unset):
    """

    enabled: bool | Unset = UNSET
    level: int | Unset = UNSET
    monthly_cap_usd_cents: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        level = self.level

        monthly_cap_usd_cents = self.monthly_cap_usd_cents

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if level is not UNSET:
            field_dict["level"] = level
        if monthly_cap_usd_cents is not UNSET:
            field_dict["monthly_cap_usd_cents"] = monthly_cap_usd_cents

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        level = d.pop("level", UNSET)

        monthly_cap_usd_cents = d.pop("monthly_cap_usd_cents", UNSET)

        set_site_surge_boost_body = cls(
            enabled=enabled,
            level=level,
            monthly_cap_usd_cents=monthly_cap_usd_cents,
        )

        return set_site_surge_boost_body
