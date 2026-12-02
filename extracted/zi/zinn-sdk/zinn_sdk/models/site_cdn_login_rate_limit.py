from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCdnLoginRateLimit")


@_attrs_define
class SiteCdnLoginRateLimit:
    """
    Attributes:
        site_id (UUID):
        supported (bool):
        enabled (bool):
        path (str):  Example: /wp-login.php.
        requests_per_period (int):
        period_seconds (int): The counting window and the block time; fixed by the provider's plan. Example: 10.
    """

    site_id: UUID
    supported: bool
    enabled: bool
    path: str
    requests_per_period: int
    period_seconds: int

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        enabled = self.enabled

        path = self.path

        requests_per_period = self.requests_per_period

        period_seconds = self.period_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "enabled": enabled,
                "path": path,
                "requests_per_period": requests_per_period,
                "period_seconds": period_seconds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        enabled = d.pop("enabled")

        path = d.pop("path")

        requests_per_period = d.pop("requests_per_period")

        period_seconds = d.pop("period_seconds")

        site_cdn_login_rate_limit = cls(
            site_id=site_id,
            supported=supported,
            enabled=enabled,
            path=path,
            requests_per_period=requests_per_period,
            period_seconds=period_seconds,
        )

        return site_cdn_login_rate_limit
