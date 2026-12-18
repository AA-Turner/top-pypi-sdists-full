from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.uptime_alert_routing import UptimeAlertRouting
    from ..models.uptime_escalation import UptimeEscalation


T = TypeVar("T", bound="UptimeMonitorUpdate")


@_attrs_define
class UptimeMonitorUpdate:
    """⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Attributes:
        enabled (bool | Unset): Pause or resume. Pausing closes any open incident.
        fast_checks (bool | Unset): Turn 30-second checks on or off for this monitor (A227). Stored either way; it takes
            effect only while the organisation holds a live 50 or 200 pack.
        name (str | Unset):
        check_from (None | str | Unset): ISO 3166-1 alpha-2 country the second-opinion check runs from, for a site that
            answers only visitors in one country. Empty or null checks from any of our locations. ⛔ A country we cannot
            check from is refused with 422 naming the countries we can (`check_from_countries` on the list) — never a silent
            fallback to another country, which would read a geofenced site as down.
        escalation (None | Unset | UptimeEscalation): Save the monitor's escalation, or `null` to switch it off. ⛔ A
            delay outside 5..1440 minutes, an empty list, or a destination that is not one of this organisation's VERIFIED
            notification destinations the caller may address (an org-level one or the caller's own personal one) is refused
            with 422, and nothing is saved.
        alerts (UptimeAlertRouting | Unset): Where this monitor's down and recovery alerts go. An empty `connection_ids`
            means every notification destination routed for the `sites` topic (the behaviour before the setting existed).
            Destinations are re-checked when an alert is sent: one deleted, unverified or muted since is not sent to.
            `email` false skips the member e-mail (never the in-app copy) only while at least one listed destination is
            healthy; if none is when the alert is sent, the e-mail goes out after all.
    """

    enabled: bool | Unset = UNSET
    fast_checks: bool | Unset = UNSET
    name: str | Unset = UNSET
    check_from: None | str | Unset = UNSET
    escalation: None | Unset | UptimeEscalation = UNSET
    alerts: UptimeAlertRouting | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.uptime_escalation import UptimeEscalation  # noqa: PLC0415

        enabled = self.enabled

        fast_checks = self.fast_checks

        name = self.name

        check_from: None | str | Unset
        if isinstance(self.check_from, Unset):
            check_from = UNSET
        else:
            check_from = self.check_from

        escalation: dict[str, Any] | None | Unset
        if isinstance(self.escalation, Unset):
            escalation = UNSET
        elif isinstance(self.escalation, UptimeEscalation):
            escalation = self.escalation.to_dict()
        else:
            escalation = self.escalation

        alerts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.alerts, Unset):
            alerts = self.alerts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if fast_checks is not UNSET:
            field_dict["fast_checks"] = fast_checks
        if name is not UNSET:
            field_dict["name"] = name
        if check_from is not UNSET:
            field_dict["check_from"] = check_from
        if escalation is not UNSET:
            field_dict["escalation"] = escalation
        if alerts is not UNSET:
            field_dict["alerts"] = alerts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_alert_routing import UptimeAlertRouting  # noqa: PLC0415
        from ..models.uptime_escalation import UptimeEscalation  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        fast_checks = d.pop("fast_checks", UNSET)

        name = d.pop("name", UNSET)

        def _parse_check_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        check_from = _parse_check_from(d.pop("check_from", UNSET))

        def _parse_escalation(data: object) -> None | Unset | UptimeEscalation:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                escalation_type_1 = UptimeEscalation.from_dict(data)

                return escalation_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UptimeEscalation, data)

        escalation = _parse_escalation(d.pop("escalation", UNSET))

        _alerts = d.pop("alerts", UNSET)
        alerts: UptimeAlertRouting | Unset
        if isinstance(_alerts, Unset):
            alerts = UNSET
        else:
            alerts = UptimeAlertRouting.from_dict(_alerts)

        uptime_monitor_update = cls(
            enabled=enabled,
            fast_checks=fast_checks,
            name=name,
            check_from=check_from,
            escalation=escalation,
            alerts=alerts,
        )

        uptime_monitor_update.additional_properties = d
        return uptime_monitor_update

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
