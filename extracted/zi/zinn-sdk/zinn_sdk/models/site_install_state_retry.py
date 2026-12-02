from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_install_state_retry_reason import SiteInstallStateRetryReason

T = TypeVar("T", bound="SiteInstallStateRetry")


@_attrs_define
class SiteInstallStateRetry:
    """
    Attributes:
        visible (bool):
        enabled (bool):
        reason (SiteInstallStateRetryReason):
        retry_after (datetime.datetime | None):
    """

    visible: bool
    enabled: bool
    reason: SiteInstallStateRetryReason
    retry_after: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        visible = self.visible

        enabled = self.enabled

        reason = self.reason.value

        retry_after: None | str
        if isinstance(self.retry_after, datetime.datetime):
            retry_after = self.retry_after.isoformat()
        else:
            retry_after = self.retry_after

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "visible": visible,
                "enabled": enabled,
                "reason": reason,
                "retry_after": retry_after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        visible = d.pop("visible")

        enabled = d.pop("enabled")

        reason = SiteInstallStateRetryReason(d.pop("reason"))

        def _parse_retry_after(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retry_after_type_0 = datetime.datetime.fromisoformat(data)

                return retry_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        retry_after = _parse_retry_after(d.pop("retry_after"))

        site_install_state_retry = cls(
            visible=visible,
            enabled=enabled,
            reason=reason,
            retry_after=retry_after,
        )

        return site_install_state_retry
