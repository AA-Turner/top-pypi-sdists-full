from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_lve_state_history_reason import SiteLveStateHistoryReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_lve_state_history_limits import SiteLveStateHistoryLimits
    from ..models.site_lve_state_history_usage import SiteLveStateHistoryUsage


T = TypeVar("T", bound="SiteLveStateHistory")


@_attrs_define
class SiteLveStateHistory:
    """When this site was actually throttled, per limit, over the last 24 hours — the only part of this payload that says
    what HAPPENED rather than what is allowed.

    ⛔ `available: false` is a real answer and is NOT the same as "no faults". Prometheus returns an empty result for a
    query that matched nothing — a wrong account label, an exporter that is not being scraped, a retention gap — and
    rendering that as a flat zero line would tell a customer who is being throttled right now that their site is fine.
    `reason` says which silence it is (`metrics_unavailable`, `no_samples`).

        Attributes:
            available (bool):
            reason (SiteLveStateHistoryReason):
            hours (int):
            limits (SiteLveStateHistoryLimits): Fault counts per limit key, oldest first.
            usage (SiteLveStateHistoryUsage | Unset): What the site actually USED over the window, beside what it may use —
                the "you are at X of Y" line. Peak and latest per resource; absent when the exporter published no usage series
                for this account.
            step_seconds (int | Unset):
    """

    available: bool
    reason: SiteLveStateHistoryReason
    hours: int
    limits: SiteLveStateHistoryLimits
    usage: SiteLveStateHistoryUsage | Unset = UNSET
    step_seconds: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        hours = self.hours

        limits = self.limits.to_dict()

        usage: dict[str, Any] | Unset = UNSET
        if not isinstance(self.usage, Unset):
            usage = self.usage.to_dict()

        step_seconds = self.step_seconds

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "hours": hours,
                "limits": limits,
            }
        )
        if usage is not UNSET:
            field_dict["usage"] = usage
        if step_seconds is not UNSET:
            field_dict["step_seconds"] = step_seconds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_lve_state_history_limits import SiteLveStateHistoryLimits  # noqa: PLC0415
        from ..models.site_lve_state_history_usage import SiteLveStateHistoryUsage  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = SiteLveStateHistoryReason(d.pop("reason"))

        hours = d.pop("hours")

        limits = SiteLveStateHistoryLimits.from_dict(d.pop("limits"))

        _usage = d.pop("usage", UNSET)
        usage: SiteLveStateHistoryUsage | Unset
        if isinstance(_usage, Unset):
            usage = UNSET
        else:
            usage = SiteLveStateHistoryUsage.from_dict(_usage)

        step_seconds = d.pop("step_seconds", UNSET)

        site_lve_state_history = cls(
            available=available,
            reason=reason,
            hours=hours,
            limits=limits,
            usage=usage,
            step_seconds=step_seconds,
        )

        return site_lve_state_history
