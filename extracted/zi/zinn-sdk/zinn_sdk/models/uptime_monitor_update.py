from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_monitor_update_http_method import UptimeMonitorUpdateHttpMethod
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.uptime_alert_routing import UptimeAlertRouting
    from ..models.uptime_escalation import UptimeEscalation
    from ..models.uptime_monitor_update_request_headers_item import UptimeMonitorUpdateRequestHeadersItem


T = TypeVar("T", bound="UptimeMonitorUpdate")


@_attrs_define
class UptimeMonitorUpdate:
    """⛔ The URL is deliberately absent — see `updateUptimeMonitor`.

    Attributes:
        tags (list[str] | Unset): The customer's own labels for the list filter. Trimmed and de-duplicated case-
            insensitively; more than ten, or one longer than 32 characters, is a 422.
        expect_text (str | Unset): The text a check must find (a website page, or a DNS answer). Read by the next check.
            Blank clears it. A port or heartbeat check, or a HEAD request, reads no text (422).
        enabled (bool | Unset): Pause or resume. Pausing closes any open incident.
        fast_checks (bool | Unset): Turn 30-second checks on or off for this monitor (A227). Stored either way; it takes
            effect only while the organisation holds a live 50 or 200 pack.
        name (str | Unset):
        expect_status (int | None | Unset): Advanced: the HTTP status the check must get back to pass. Null = any
            200-399. An expected 3xx is matched on the redirect itself (it is not followed).
        timeout_seconds (int | None | Unset): Advanced: seconds before the check counts as failed. Null = 10.
        failures_before_down (int | None | Unset): retries (every check kind): failed checks in a row before the monitor
            is down and alerts go out. Null = 2. Each failed check is already confirmed from a second location before it
            counts.
        http_method (UptimeMonitorUpdateHttpMethod | Unset): Advanced: the request method. HEAD reads no body, so it
            cannot be combined with `expect_text` (422). POST, PUT and PATCH (A2) may send `request_body` and never follow a
            redirect: the redirect itself is the answer.
        request_headers (list[UptimeMonitorUpdateRequestHeadersItem] | Unset): A2: custom request headers, at most 10,
            each name once (case-insensitive). A header with the same name as one of ours (User-Agent, Accept, Cache-
            Control) replaces it. Host, Content-Length, Connection, Transfer-Encoding, TE, Upgrade, Keep-Alive, Trailer,
            Expect and Proxy-* are refused (422), as is a value with a line break. Values are sealed at rest and never
            returned. Sending the list replaces every stored header; omit it to keep them.
        request_body (str | Unset): A2: the request body, at most 4096 UTF-8 bytes. Only POST, PUT and PATCH send a
            body; a body with GET or HEAD is refused (422). Omit it to keep the stored body; send an empty string to clear
            it.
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

    tags: list[str] | Unset = UNSET
    expect_text: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    fast_checks: bool | Unset = UNSET
    name: str | Unset = UNSET
    expect_status: int | None | Unset = UNSET
    timeout_seconds: int | None | Unset = UNSET
    failures_before_down: int | None | Unset = UNSET
    http_method: UptimeMonitorUpdateHttpMethod | Unset = UNSET
    request_headers: list[UptimeMonitorUpdateRequestHeadersItem] | Unset = UNSET
    request_body: str | Unset = UNSET
    check_from: None | str | Unset = UNSET
    escalation: None | Unset | UptimeEscalation = UNSET
    alerts: UptimeAlertRouting | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.uptime_escalation import UptimeEscalation  # noqa: PLC0415

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        expect_text = self.expect_text

        enabled = self.enabled

        fast_checks = self.fast_checks

        name = self.name

        expect_status: int | None | Unset
        if isinstance(self.expect_status, Unset):
            expect_status = UNSET
        else:
            expect_status = self.expect_status

        timeout_seconds: int | None | Unset
        if isinstance(self.timeout_seconds, Unset):
            timeout_seconds = UNSET
        else:
            timeout_seconds = self.timeout_seconds

        failures_before_down: int | None | Unset
        if isinstance(self.failures_before_down, Unset):
            failures_before_down = UNSET
        else:
            failures_before_down = self.failures_before_down

        http_method: str | Unset = UNSET
        if not isinstance(self.http_method, Unset):
            http_method = self.http_method.value

        request_headers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.request_headers, Unset):
            request_headers = []
            for request_headers_item_data in self.request_headers:
                request_headers_item = request_headers_item_data.to_dict()
                request_headers.append(request_headers_item)

        request_body = self.request_body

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
        if tags is not UNSET:
            field_dict["tags"] = tags
        if expect_text is not UNSET:
            field_dict["expect_text"] = expect_text
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if fast_checks is not UNSET:
            field_dict["fast_checks"] = fast_checks
        if name is not UNSET:
            field_dict["name"] = name
        if expect_status is not UNSET:
            field_dict["expect_status"] = expect_status
        if timeout_seconds is not UNSET:
            field_dict["timeout_seconds"] = timeout_seconds
        if failures_before_down is not UNSET:
            field_dict["failures_before_down"] = failures_before_down
        if http_method is not UNSET:
            field_dict["http_method"] = http_method
        if request_headers is not UNSET:
            field_dict["request_headers"] = request_headers
        if request_body is not UNSET:
            field_dict["request_body"] = request_body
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
        from ..models.uptime_monitor_update_request_headers_item import UptimeMonitorUpdateRequestHeadersItem  # noqa: PLC0415

        d = dict(src_dict)
        tags = cast(list[str], d.pop("tags", UNSET))

        expect_text = d.pop("expect_text", UNSET)

        enabled = d.pop("enabled", UNSET)

        fast_checks = d.pop("fast_checks", UNSET)

        name = d.pop("name", UNSET)

        def _parse_expect_status(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        expect_status = _parse_expect_status(d.pop("expect_status", UNSET))

        def _parse_timeout_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        timeout_seconds = _parse_timeout_seconds(d.pop("timeout_seconds", UNSET))

        def _parse_failures_before_down(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        failures_before_down = _parse_failures_before_down(d.pop("failures_before_down", UNSET))

        _http_method = d.pop("http_method", UNSET)
        http_method: UptimeMonitorUpdateHttpMethod | Unset
        if isinstance(_http_method, Unset):
            http_method = UNSET
        else:
            http_method = UptimeMonitorUpdateHttpMethod(_http_method)

        _request_headers = d.pop("request_headers", UNSET)
        request_headers: list[UptimeMonitorUpdateRequestHeadersItem] | Unset = UNSET
        if _request_headers is not UNSET:
            request_headers = []
            for request_headers_item_data in _request_headers:
                request_headers_item = UptimeMonitorUpdateRequestHeadersItem.from_dict(request_headers_item_data)

                request_headers.append(request_headers_item)

        request_body = d.pop("request_body", UNSET)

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
            tags=tags,
            expect_text=expect_text,
            enabled=enabled,
            fast_checks=fast_checks,
            name=name,
            expect_status=expect_status,
            timeout_seconds=timeout_seconds,
            failures_before_down=failures_before_down,
            http_method=http_method,
            request_headers=request_headers,
            request_body=request_body,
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
