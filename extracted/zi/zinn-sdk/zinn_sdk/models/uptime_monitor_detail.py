from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_monitor_down_reason import UptimeMonitorDownReason
from ..models.uptime_monitor_http_method import UptimeMonitorHttpMethod
from ..models.uptime_monitor_kind import UptimeMonitorKind
from ..models.uptime_monitor_state import UptimeMonitorState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.uptime_alert_routing import UptimeAlertRouting
    from ..models.uptime_escalation import UptimeEscalation
    from ..models.uptime_heartbeat import UptimeHeartbeat
    from ..models.uptime_history_point import UptimeHistoryPoint
    from ..models.uptime_incident import UptimeIncident
    from ..models.uptime_migration_offer import UptimeMigrationOffer
    from ..models.uptime_monitor_domain_expiry_type_0 import UptimeMonitorDomainExpiryType0
    from ..models.uptime_monitor_request_headers_item import UptimeMonitorRequestHeadersItem
    from ..models.uptime_monitor_target_type_0 import UptimeMonitorTargetType0
    from ..models.uptime_summary import UptimeSummary
    from ..models.uptime_vitals_point import UptimeVitalsPoint


T = TypeVar("T", bound="UptimeMonitorDetail")


@_attrs_define
class UptimeMonitorDetail:
    """
    Attributes:
        id (UUID):
        url (str):
        state (UptimeMonitorState): ⛔ `unknown` is a real state and is not a synonym for `up` — it means "not checked
            yet" and is excluded from every uptime percentage.
        enabled (bool):
        created_at (datetime.datetime):
        tags (list[str] | Unset): The customer's own labels for the list filter. Trimmed and de-duplicated case-
            insensitively; more than ten, or one longer than 32 characters, is a 422.
        name (str | Unset):
        expect_text (str | Unset):
        expect_status (int | None | Unset): Advanced: the HTTP status the check must get back to pass. Null = any
            200-399. An expected 3xx is matched on the redirect itself (it is not followed).
        timeout_seconds (int | None | Unset): Advanced: seconds before the check counts as failed. Null = 10.
        failures_before_down (int | None | Unset): retries (every check kind): failed checks in a row before the monitor
            is down and alerts go out. Null = 2. Each failed check is already confirmed from a second location before it
            counts.
        http_method (UptimeMonitorHttpMethod | Unset): Advanced: the request method. HEAD reads no body, so it cannot be
            combined with `expect_text` (422). POST, PUT and PATCH (A2) may send `request_body` and never follow a redirect:
            the redirect itself is the answer.
        request_headers (list[UptimeMonitorRequestHeadersItem] | Unset): A2: the custom request headers by name. A value
            is sealed at rest and never returned; `has_value` says one is stored.
        request_body (str | Unset): A2: the request body sent with POST, PUT or PATCH; empty = none.
        check_from (None | str | Unset): Upper-case ISO alpha-2 country the second-opinion check runs from; null = any
            of our locations.
        fast_checks (bool | Unset): The 30-second switch (A227). A preference: it applies only while the organisation
            holds a live 50 or 200 pack (`fast_checks_available` on the allowance); otherwise the monitor keeps its 60- or
            300-second cadence.
        escalation (None | Unset | UptimeEscalation): Who else is told when an outage lasts this long; null = off.
        alerts (UptimeAlertRouting | Unset): Where this monitor's down and recovery alerts go. An empty `connection_ids`
            means every notification destination routed for the `sites` topic (the behaviour before the setting existed).
            Destinations are re-checked when an alert is sent: one deleted, unverified or muted since is not sent to.
            `email` false skips the member e-mail (never the in-app copy) only while at least one listed destination is
            healthy; if none is when the alert is sent, the e-mail goes out after all.
        site_deleted (bool | Unset): True when we stopped this monitor because its site was deleted. Its history is
            kept, it is left out of reports and status pages, and it resumes if the site is restored. Setting `enabled` to
            true watches the address again without the site.
        site_id (None | Unset | UUID): Set only when the address happens to be one of this organisation's own sites.
            Navigation only — the monitor works identically without it, and must, because the product exists to watch
            addresses we do not host.
        last_result_at (datetime.datetime | None | Unset):
        last_up_at (datetime.datetime | None | Unset):
        last_down_at (datetime.datetime | None | Unset):
        cert_expires_at (datetime.datetime | None | Unset): When the HTTPS certificate expires, read once a day; null
            until read.
        down_reason (UptimeMonitorDownReason | Unset): The open incident's enumerated cause; null when the monitor has
            no open incident. `heartbeat` = a heartbeat monitor's job did not ping within its period + grace. `record` (B) =
            a DNS monitor's record did not hold the expected value. A code, never a sentence: the screen renders it. `tls`
            or `connection` on an https:// address is how an http-only site typed without a scheme fails, and the dashboard
            offers to watch the http:// address instead.
        summary (UptimeSummary | Unset):
        kind (UptimeMonitorKind | Unset): `Http` = we fetch the address; `heartbeat` = the customer's scheduled job
            pings us and silence past period + grace is DOWN. A heartbeat's `url` is a synthetic
            `https://heartbeat.invalid/<id>` that is never probed. B: `port` = a TCP connection must open (`url` is
            `tcp://host:port`; this is also the "ping" check, as ICMP cannot be sent from our probers); `dns` = the name
            must have a record of the type, holding `expect_text` when set (`url` is `dns://name/TYPE`). Both are confirmed
            from a second provider before a monitor goes DOWN.
        target (None | Unset | UptimeMonitorTargetType0): B, what a `port` or `dns` monitor checks; null for `http` and
            `heartbeat`.
        heartbeat (None | Unset | UptimeHeartbeat): timing and ping URL; null for an HTTP monitor.
        domain_expiry (None | Unset | UptimeMonitorDomainExpiryType0): The monitored address's registrable domain and
            whether this organisation watches it on the domain watchlist (`/v1/domain-watches`), which reads the expiry date
            and sends the expiry reminders. Null for a heartbeat or a bare IP address. To start watching, `POST /v1/domain-
            watches` with `fqdn` = `name`.
        history (list[UptimeHistoryPoint] | Unset):
        incidents (list[UptimeIncident] | Unset):
        vitals (list[UptimeVitalsPoint] | Unset):
        migration_offer (None | Unset | UptimeMigrationOffer):
    """

    id: UUID
    url: str
    state: UptimeMonitorState
    enabled: bool
    created_at: datetime.datetime
    tags: list[str] | Unset = UNSET
    name: str | Unset = UNSET
    expect_text: str | Unset = UNSET
    expect_status: int | None | Unset = UNSET
    timeout_seconds: int | None | Unset = UNSET
    failures_before_down: int | None | Unset = UNSET
    http_method: UptimeMonitorHttpMethod | Unset = UNSET
    request_headers: list[UptimeMonitorRequestHeadersItem] | Unset = UNSET
    request_body: str | Unset = UNSET
    check_from: None | str | Unset = UNSET
    fast_checks: bool | Unset = UNSET
    escalation: None | Unset | UptimeEscalation = UNSET
    alerts: UptimeAlertRouting | Unset = UNSET
    site_deleted: bool | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    last_result_at: datetime.datetime | None | Unset = UNSET
    last_up_at: datetime.datetime | None | Unset = UNSET
    last_down_at: datetime.datetime | None | Unset = UNSET
    cert_expires_at: datetime.datetime | None | Unset = UNSET
    down_reason: UptimeMonitorDownReason | Unset = UNSET
    summary: UptimeSummary | Unset = UNSET
    kind: UptimeMonitorKind | Unset = UNSET
    target: None | Unset | UptimeMonitorTargetType0 = UNSET
    heartbeat: None | Unset | UptimeHeartbeat = UNSET
    domain_expiry: None | Unset | UptimeMonitorDomainExpiryType0 = UNSET
    history: list[UptimeHistoryPoint] | Unset = UNSET
    incidents: list[UptimeIncident] | Unset = UNSET
    vitals: list[UptimeVitalsPoint] | Unset = UNSET
    migration_offer: None | Unset | UptimeMigrationOffer = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.uptime_escalation import UptimeEscalation  # noqa: PLC0415
        from ..models.uptime_heartbeat import UptimeHeartbeat  # noqa: PLC0415
        from ..models.uptime_migration_offer import UptimeMigrationOffer  # noqa: PLC0415
        from ..models.uptime_monitor_domain_expiry_type_0 import UptimeMonitorDomainExpiryType0  # noqa: PLC0415
        from ..models.uptime_monitor_target_type_0 import UptimeMonitorTargetType0  # noqa: PLC0415

        id = str(self.id)

        url = self.url

        state = self.state.value

        enabled = self.enabled

        created_at = self.created_at.isoformat()

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        name = self.name

        expect_text = self.expect_text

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

        fast_checks = self.fast_checks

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

        site_deleted = self.site_deleted

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        last_result_at: None | str | Unset
        if isinstance(self.last_result_at, Unset):
            last_result_at = UNSET
        elif isinstance(self.last_result_at, datetime.datetime):
            last_result_at = self.last_result_at.isoformat()
        else:
            last_result_at = self.last_result_at

        last_up_at: None | str | Unset
        if isinstance(self.last_up_at, Unset):
            last_up_at = UNSET
        elif isinstance(self.last_up_at, datetime.datetime):
            last_up_at = self.last_up_at.isoformat()
        else:
            last_up_at = self.last_up_at

        last_down_at: None | str | Unset
        if isinstance(self.last_down_at, Unset):
            last_down_at = UNSET
        elif isinstance(self.last_down_at, datetime.datetime):
            last_down_at = self.last_down_at.isoformat()
        else:
            last_down_at = self.last_down_at

        cert_expires_at: None | str | Unset
        if isinstance(self.cert_expires_at, Unset):
            cert_expires_at = UNSET
        elif isinstance(self.cert_expires_at, datetime.datetime):
            cert_expires_at = self.cert_expires_at.isoformat()
        else:
            cert_expires_at = self.cert_expires_at

        down_reason: str | Unset = UNSET
        if not isinstance(self.down_reason, Unset):
            down_reason = self.down_reason.value

        summary: dict[str, Any] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = self.summary.to_dict()

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        target: dict[str, Any] | None | Unset
        if isinstance(self.target, Unset):
            target = UNSET
        elif isinstance(self.target, UptimeMonitorTargetType0):
            target = self.target.to_dict()
        else:
            target = self.target

        heartbeat: dict[str, Any] | None | Unset
        if isinstance(self.heartbeat, Unset):
            heartbeat = UNSET
        elif isinstance(self.heartbeat, UptimeHeartbeat):
            heartbeat = self.heartbeat.to_dict()
        else:
            heartbeat = self.heartbeat

        domain_expiry: dict[str, Any] | None | Unset
        if isinstance(self.domain_expiry, Unset):
            domain_expiry = UNSET
        elif isinstance(self.domain_expiry, UptimeMonitorDomainExpiryType0):
            domain_expiry = self.domain_expiry.to_dict()
        else:
            domain_expiry = self.domain_expiry

        history: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.history, Unset):
            history = []
            for history_item_data in self.history:
                history_item = history_item_data.to_dict()
                history.append(history_item)

        incidents: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.incidents, Unset):
            incidents = []
            for incidents_item_data in self.incidents:
                incidents_item = incidents_item_data.to_dict()
                incidents.append(incidents_item)

        vitals: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.vitals, Unset):
            vitals = []
            for vitals_item_data in self.vitals:
                vitals_item = vitals_item_data.to_dict()
                vitals.append(vitals_item)

        migration_offer: dict[str, Any] | None | Unset
        if isinstance(self.migration_offer, Unset):
            migration_offer = UNSET
        elif isinstance(self.migration_offer, UptimeMigrationOffer):
            migration_offer = self.migration_offer.to_dict()
        else:
            migration_offer = self.migration_offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "url": url,
                "state": state,
                "enabled": enabled,
                "created_at": created_at,
            }
        )
        if tags is not UNSET:
            field_dict["tags"] = tags
        if name is not UNSET:
            field_dict["name"] = name
        if expect_text is not UNSET:
            field_dict["expect_text"] = expect_text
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
        if fast_checks is not UNSET:
            field_dict["fast_checks"] = fast_checks
        if escalation is not UNSET:
            field_dict["escalation"] = escalation
        if alerts is not UNSET:
            field_dict["alerts"] = alerts
        if site_deleted is not UNSET:
            field_dict["site_deleted"] = site_deleted
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if last_result_at is not UNSET:
            field_dict["last_result_at"] = last_result_at
        if last_up_at is not UNSET:
            field_dict["last_up_at"] = last_up_at
        if last_down_at is not UNSET:
            field_dict["last_down_at"] = last_down_at
        if cert_expires_at is not UNSET:
            field_dict["cert_expires_at"] = cert_expires_at
        if down_reason is not UNSET:
            field_dict["down_reason"] = down_reason
        if summary is not UNSET:
            field_dict["summary"] = summary
        if kind is not UNSET:
            field_dict["kind"] = kind
        if target is not UNSET:
            field_dict["target"] = target
        if heartbeat is not UNSET:
            field_dict["heartbeat"] = heartbeat
        if domain_expiry is not UNSET:
            field_dict["domain_expiry"] = domain_expiry
        if history is not UNSET:
            field_dict["history"] = history
        if incidents is not UNSET:
            field_dict["incidents"] = incidents
        if vitals is not UNSET:
            field_dict["vitals"] = vitals
        if migration_offer is not UNSET:
            field_dict["migration_offer"] = migration_offer

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_alert_routing import UptimeAlertRouting  # noqa: PLC0415
        from ..models.uptime_escalation import UptimeEscalation  # noqa: PLC0415
        from ..models.uptime_heartbeat import UptimeHeartbeat  # noqa: PLC0415
        from ..models.uptime_history_point import UptimeHistoryPoint  # noqa: PLC0415
        from ..models.uptime_incident import UptimeIncident  # noqa: PLC0415
        from ..models.uptime_migration_offer import UptimeMigrationOffer  # noqa: PLC0415
        from ..models.uptime_monitor_domain_expiry_type_0 import UptimeMonitorDomainExpiryType0  # noqa: PLC0415
        from ..models.uptime_monitor_request_headers_item import UptimeMonitorRequestHeadersItem  # noqa: PLC0415
        from ..models.uptime_monitor_target_type_0 import UptimeMonitorTargetType0  # noqa: PLC0415
        from ..models.uptime_summary import UptimeSummary  # noqa: PLC0415
        from ..models.uptime_vitals_point import UptimeVitalsPoint  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        url = d.pop("url")

        state = UptimeMonitorState(d.pop("state"))

        enabled = d.pop("enabled")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        tags = cast(list[str], d.pop("tags", UNSET))

        name = d.pop("name", UNSET)

        expect_text = d.pop("expect_text", UNSET)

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
        http_method: UptimeMonitorHttpMethod | Unset
        if isinstance(_http_method, Unset):
            http_method = UNSET
        else:
            http_method = UptimeMonitorHttpMethod(_http_method)

        _request_headers = d.pop("request_headers", UNSET)
        request_headers: list[UptimeMonitorRequestHeadersItem] | Unset = UNSET
        if _request_headers is not UNSET:
            request_headers = []
            for request_headers_item_data in _request_headers:
                request_headers_item = UptimeMonitorRequestHeadersItem.from_dict(request_headers_item_data)

                request_headers.append(request_headers_item)

        request_body = d.pop("request_body", UNSET)

        def _parse_check_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        check_from = _parse_check_from(d.pop("check_from", UNSET))

        fast_checks = d.pop("fast_checks", UNSET)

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

        site_deleted = d.pop("site_deleted", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_last_result_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_result_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_result_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_result_at = _parse_last_result_at(d.pop("last_result_at", UNSET))

        def _parse_last_up_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_up_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_up_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_up_at = _parse_last_up_at(d.pop("last_up_at", UNSET))

        def _parse_last_down_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_down_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_down_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_down_at = _parse_last_down_at(d.pop("last_down_at", UNSET))

        def _parse_cert_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cert_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return cert_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cert_expires_at = _parse_cert_expires_at(d.pop("cert_expires_at", UNSET))

        _down_reason = d.pop("down_reason", UNSET)
        down_reason: UptimeMonitorDownReason | Unset
        if isinstance(_down_reason, Unset):
            down_reason = UNSET
        else:
            down_reason = UptimeMonitorDownReason(_down_reason)

        _summary = d.pop("summary", UNSET)
        summary: UptimeSummary | Unset
        if isinstance(_summary, Unset):
            summary = UNSET
        else:
            summary = UptimeSummary.from_dict(_summary)

        _kind = d.pop("kind", UNSET)
        kind: UptimeMonitorKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = UptimeMonitorKind(_kind)

        def _parse_target(data: object) -> None | Unset | UptimeMonitorTargetType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                target_type_0 = UptimeMonitorTargetType0.from_dict(data)

                return target_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UptimeMonitorTargetType0, data)

        target = _parse_target(d.pop("target", UNSET))

        def _parse_heartbeat(data: object) -> None | Unset | UptimeHeartbeat:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                heartbeat_type_1 = UptimeHeartbeat.from_dict(data)

                return heartbeat_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UptimeHeartbeat, data)

        heartbeat = _parse_heartbeat(d.pop("heartbeat", UNSET))

        def _parse_domain_expiry(data: object) -> None | Unset | UptimeMonitorDomainExpiryType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                domain_expiry_type_0 = UptimeMonitorDomainExpiryType0.from_dict(data)

                return domain_expiry_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UptimeMonitorDomainExpiryType0, data)

        domain_expiry = _parse_domain_expiry(d.pop("domain_expiry", UNSET))

        _history = d.pop("history", UNSET)
        history: list[UptimeHistoryPoint] | Unset = UNSET
        if _history is not UNSET:
            history = []
            for history_item_data in _history:
                history_item = UptimeHistoryPoint.from_dict(history_item_data)

                history.append(history_item)

        _incidents = d.pop("incidents", UNSET)
        incidents: list[UptimeIncident] | Unset = UNSET
        if _incidents is not UNSET:
            incidents = []
            for incidents_item_data in _incidents:
                incidents_item = UptimeIncident.from_dict(incidents_item_data)

                incidents.append(incidents_item)

        _vitals = d.pop("vitals", UNSET)
        vitals: list[UptimeVitalsPoint] | Unset = UNSET
        if _vitals is not UNSET:
            vitals = []
            for vitals_item_data in _vitals:
                vitals_item = UptimeVitalsPoint.from_dict(vitals_item_data)

                vitals.append(vitals_item)

        def _parse_migration_offer(data: object) -> None | Unset | UptimeMigrationOffer:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                migration_offer_type_1 = UptimeMigrationOffer.from_dict(data)

                return migration_offer_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UptimeMigrationOffer, data)

        migration_offer = _parse_migration_offer(d.pop("migration_offer", UNSET))

        uptime_monitor_detail = cls(
            id=id,
            url=url,
            state=state,
            enabled=enabled,
            created_at=created_at,
            tags=tags,
            name=name,
            expect_text=expect_text,
            expect_status=expect_status,
            timeout_seconds=timeout_seconds,
            failures_before_down=failures_before_down,
            http_method=http_method,
            request_headers=request_headers,
            request_body=request_body,
            check_from=check_from,
            fast_checks=fast_checks,
            escalation=escalation,
            alerts=alerts,
            site_deleted=site_deleted,
            site_id=site_id,
            last_result_at=last_result_at,
            last_up_at=last_up_at,
            last_down_at=last_down_at,
            cert_expires_at=cert_expires_at,
            down_reason=down_reason,
            summary=summary,
            kind=kind,
            target=target,
            heartbeat=heartbeat,
            domain_expiry=domain_expiry,
            history=history,
            incidents=incidents,
            vitals=vitals,
            migration_offer=migration_offer,
        )

        uptime_monitor_detail.additional_properties = d
        return uptime_monitor_detail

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
