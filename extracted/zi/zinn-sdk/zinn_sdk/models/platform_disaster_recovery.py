from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.disaster_recovery_check import DisasterRecoveryCheck


T = TypeVar("T", bound="PlatformDisasterRecovery")


@_attrs_define
class PlatformDisasterRecovery:
    """
    Attributes:
        checked_at (datetime.datetime):
        available (bool): False when the DR read credential is not configured - never "all healthy".
        unavailable_reason (str):
        healthy (bool): Available and every check healthy.
        checks (list[DisasterRecoveryCheck]):
    """

    checked_at: datetime.datetime
    available: bool
    unavailable_reason: str
    healthy: bool
    checks: list[DisasterRecoveryCheck]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked_at = self.checked_at.isoformat()

        available = self.available

        unavailable_reason = self.unavailable_reason

        healthy = self.healthy

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checked_at": checked_at,
                "available": available,
                "unavailable_reason": unavailable_reason,
                "healthy": healthy,
                "checks": checks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.disaster_recovery_check import DisasterRecoveryCheck  # noqa: PLC0415

        d = dict(src_dict)
        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        available = d.pop("available")

        unavailable_reason = d.pop("unavailable_reason")

        healthy = d.pop("healthy")

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = DisasterRecoveryCheck.from_dict(checks_item_data)

            checks.append(checks_item)

        platform_disaster_recovery = cls(
            checked_at=checked_at,
            available=available,
            unavailable_reason=unavailable_reason,
            healthy=healthy,
            checks=checks,
        )

        platform_disaster_recovery.additional_properties = d
        return platform_disaster_recovery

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
