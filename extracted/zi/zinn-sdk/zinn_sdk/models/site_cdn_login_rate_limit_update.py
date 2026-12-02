from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnLoginRateLimitUpdate")


@_attrs_define
class SiteCdnLoginRateLimitUpdate:
    """
    Attributes:
        enabled (bool):
        path (str | Unset):
        requests_per_period (int | Unset):
    """

    enabled: bool
    path: str | Unset = UNSET
    requests_per_period: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        path = self.path

        requests_per_period = self.requests_per_period

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if requests_per_period is not UNSET:
            field_dict["requests_per_period"] = requests_per_period

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        path = d.pop("path", UNSET)

        requests_per_period = d.pop("requests_per_period", UNSET)

        site_cdn_login_rate_limit_update = cls(
            enabled=enabled,
            path=path,
            requests_per_period=requests_per_period,
        )

        return site_cdn_login_rate_limit_update
