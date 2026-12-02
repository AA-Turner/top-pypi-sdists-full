from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_status_verdict import PlatformStatusVerdict

if TYPE_CHECKING:
    from ..models.active_alert import ActiveAlert


T = TypeVar("T", bound="PlatformStatus")


@_attrs_define
class PlatformStatus:
    """Is anything wrong right now. The same content the alert e-mails carry, without waiting for one to arrive.

    `verdict: unknown` is a first-class answer and OUTRANKS the counts. If Alertmanager could not be read, or the
    always-firing `Watchdog` heartbeat is absent, then an empty alert list proves nothing - it means the thing that
    reports problems is itself broken. A screen that rendered that as green would be the false-green this platform has
    shipped repeatedly.

        Attributes:
            verdict (PlatformStatusVerdict):
            readable (bool): Alertmanager answered. False means the state is UNKNOWN, never healthy.
            unreadable_reason (str):
            pipeline_proven (bool): The `Watchdog` heartbeat was present, so alerting itself is alive. It is filtered out of
                `alerts` because it always fires; its ABSENCE is the signal.
            critical_count (int):
            warning_count (int):
            alerts (list[ActiveAlert]):
    """

    verdict: PlatformStatusVerdict
    readable: bool
    unreadable_reason: str
    pipeline_proven: bool
    critical_count: int
    warning_count: int
    alerts: list[ActiveAlert]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verdict = self.verdict.value

        readable = self.readable

        unreadable_reason = self.unreadable_reason

        pipeline_proven = self.pipeline_proven

        critical_count = self.critical_count

        warning_count = self.warning_count

        alerts = []
        for alerts_item_data in self.alerts:
            alerts_item = alerts_item_data.to_dict()
            alerts.append(alerts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verdict": verdict,
                "readable": readable,
                "unreadable_reason": unreadable_reason,
                "pipeline_proven": pipeline_proven,
                "critical_count": critical_count,
                "warning_count": warning_count,
                "alerts": alerts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.active_alert import ActiveAlert  # noqa: PLC0415

        d = dict(src_dict)
        verdict = PlatformStatusVerdict(d.pop("verdict"))

        readable = d.pop("readable")

        unreadable_reason = d.pop("unreadable_reason")

        pipeline_proven = d.pop("pipeline_proven")

        critical_count = d.pop("critical_count")

        warning_count = d.pop("warning_count")

        alerts = []
        _alerts = d.pop("alerts")
        for alerts_item_data in _alerts:
            alerts_item = ActiveAlert.from_dict(alerts_item_data)

            alerts.append(alerts_item)

        platform_status = cls(
            verdict=verdict,
            readable=readable,
            unreadable_reason=unreadable_reason,
            pipeline_proven=pipeline_proven,
            critical_count=critical_count,
            warning_count=warning_count,
            alerts=alerts,
        )

        platform_status.additional_properties = d
        return platform_status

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
