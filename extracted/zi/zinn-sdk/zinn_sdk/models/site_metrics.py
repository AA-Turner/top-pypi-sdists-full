from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_metrics_ssl_status import SiteMetricsSslStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_error_rate import SiteErrorRate
    from ..models.site_traffic_day import SiteTrafficDay


T = TypeVar("T", bound="SiteMetrics")


@_attrs_define
class SiteMetrics:
    """Point-in-time per-site usage for the Overview panel. Collected asynchronously off the request path (see
    `getSiteMetrics`); when no sample exists yet `available` is `false` and the counters are `null`.

    **Which producer fills which field** (contract C2 — this is the published shape, no other lane invents one).
    `available` gates the *usage* counters only, and `performance` carries its own flag, because the two come from
    different producers and one can be live while the other is not:

    * `bandwidth_mb`, `visits`, `bandwidth_series`, `collected_at` — the **traffic
     collector**. Live: a daily roll-up reads per-site byte/request/
     visitor counters that the worker box aggregates from its own access logs and
     Alloy pushes to Prometheus, and writes them to `SiteTrafficSample`. `available`
     gates these. They report `null` until a box is actually reporting, and a sample
     whose on-box exporter has gone stale is discarded rather than repeated — a dead
     box must not keep serving its last good day for ever.
    * `disk_used_mb` — the **hourly resource collector** (`SiteResourceSample`, /), read back here as a stored row and
    never as a call to the box. Reported
     only while that reading is FRESH; a stale one reports `null`, because this
     envelope carries no per-field measurement time for disk and an old figure would
     present itself as current. The live, authoritative answer — which costs an SSH
     round trip — is `getSiteQuota`, which is why it is a separate route.
    * `disk_limit_mb` — the ceiling the box actually ENFORCES, from the stored fleet
     snapshot. ⛔ Not the plan allowance: what a customer BOUGHT (`disk_allowance_gb`
     on `getSiteQuota`) and what is enforced are different quantities and they drift,
     so neither is ever substituted for the other. `null` when no ceiling is stored.
    * `php_version` — the site's own column, written by `setSitePhpVersion`. * `ssl_status`, `ssl_expires_at` — the
    managed CDN zone where one fronts the site,
     otherwise the site's own certificate as the SSL surface last measured it. Never a
     live TLS probe on this path.
    * `error_rate` — the **error-rate collector**, with its own flag.
     Hourly counts of HTTP 4xx/5xx and PHP fatals/notices per site, read out of Loki,
     where LiteSpeed's logs already arrive.


    ⛔ This list said `disk_used_mb`, `disk_limit_mb`, `php_version` and `ssl_*` were produced by a collector that was
    *"not yet running"*, and described a `performance` block that no longer exists in this schema. Three of those four
    had since been wired and the fourth was retired — so the published contract was describing an endpoint we had
    stopped shipping. Corrected with the disk fix.

    Consumers must render an unavailable block as "not yet available" and must **not** substitute zeros — a site showing
    0 MB of disk and 0 throttling looks healthy and is indistinguishable from one that has never been measured.

        Attributes:
            available (bool): Whether a metrics sample has been collected for this site yet.
            disk_used_mb (int | None): Disk the site is using, in MB, from the newest stored hourly reading. `null` when
                nothing has measured it yet **or** when the newest reading is too old to present as current — the two are
                deliberately the same answer here, because both mean "we cannot tell you what it is right now". `getSiteQuota`
                takes the live measurement. Example: 164.
            disk_limit_mb (int | None): The disk ceiling ENFORCED on the box, in MB, as last stored. `null` when no ceiling
                is recorded. ⛔ Not the plan allowance — see `getSiteQuota`, which returns both separately because they are
                different quantities. Example: 1024.
            bandwidth_mb (int | None): Bandwidth used in the current period.
            visits (int | None):
            bandwidth_series (list[int]): Recent daily bandwidth samples (MB), oldest first — for the usage chart. Empty
                when unavailable.
            traffic_days (list[SiteTrafficDay]): Visitor figures per measured UTC day, oldest first, up to the last complete
                day. A day that was not measured is absent, never zero.
            collected_at (datetime.datetime | None): When this sample was collected; null when unavailable.
            error_rate (SiteErrorRate): HTTP and PHP errors for one site over the newest closed collection window.

                What `features/uptime-monitoring` sells: *"HTTP and PHP errors captured per site, so a fatal from a bad plugin
                update or a broken deploy surfaces as an error rate rather than as a customer complaint days later."*

                **It is a rate, so the denominator ships with it.** `requests_total` is the number of requests the same window
                served; 40 fatals against 4,000,000 requests and 40 against 40 are the same count and opposite emergencies.
                Never compute a rate against a denominator taken from a different window.

                **Fatals and non-fatals are counted separately.** `php_fatal` is what took a page down (`PHP Fatal error` /
                `Parse error`); `php_error` is warnings, notices and deprecations. A site can serve correctly for years while
                emitting the latter, so folding them together would raise an alarm on almost every site.

                Counts are `null` — never `0` — when nothing has been collected. A zero asserts "this site threw no errors",
                which no absent sample supports, and it renders as a healthy site.

                Collected asynchronously off the request path, with its own `available` flag independent of the parent
                envelope's: the error collector and the usage collector are different producers and either can be live while the
                other is not.
            php_version (str | Unset): The PHP version the site runs; empty when not applicable/unknown. Example: 8.3.
            serving_ok (bool | None | Unset): Whether the site actually answered over HTTPS **from outside the box** at
                `serving_checked_at`, established by the recurring serving sweep rather than on this request.
                `null` means **nobody has established this**, and is not `false`. The distinction is load-bearing: `status:
                active` is written once at provisioning and says nothing about whether the site still serves, and reporting
                `false` for "we have not looked" would replace that silence with a fabricated outage.
            serving_checked_at (datetime.datetime | None | Unset): When a DEFINITE serving verdict was last obtained; `null`
                until one has been. Deliberately separate from the sweep's rotation cursor, which advances for every site the
                sweep reaches — including ones it could not judge — so that a staleness alarm on this field still means
                something.
            serving_detail (str | Unset): The short status line behind `serving_ok` — `"HTTP 522"`, `"ConnectTimeout"`.
                Never a raw vendor response body.
                 Example: HTTP 522.
            ssl_status (SiteMetricsSslStatus | Unset): The site's TLS certificate state.
            ssl_expires_at (datetime.datetime | None | Unset):
    """

    available: bool
    disk_used_mb: int | None
    disk_limit_mb: int | None
    bandwidth_mb: int | None
    visits: int | None
    bandwidth_series: list[int]
    traffic_days: list[SiteTrafficDay]
    collected_at: datetime.datetime | None
    error_rate: SiteErrorRate
    php_version: str | Unset = UNSET
    serving_ok: bool | None | Unset = UNSET
    serving_checked_at: datetime.datetime | None | Unset = UNSET
    serving_detail: str | Unset = UNSET
    ssl_status: SiteMetricsSslStatus | Unset = UNSET
    ssl_expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        disk_used_mb: int | None
        disk_used_mb = self.disk_used_mb

        disk_limit_mb: int | None
        disk_limit_mb = self.disk_limit_mb

        bandwidth_mb: int | None
        bandwidth_mb = self.bandwidth_mb

        visits: int | None
        visits = self.visits

        bandwidth_series = self.bandwidth_series

        traffic_days = []
        for traffic_days_item_data in self.traffic_days:
            traffic_days_item = traffic_days_item_data.to_dict()
            traffic_days.append(traffic_days_item)

        collected_at: None | str
        if isinstance(self.collected_at, datetime.datetime):
            collected_at = self.collected_at.isoformat()
        else:
            collected_at = self.collected_at

        error_rate = self.error_rate.to_dict()

        php_version = self.php_version

        serving_ok: bool | None | Unset
        if isinstance(self.serving_ok, Unset):
            serving_ok = UNSET
        else:
            serving_ok = self.serving_ok

        serving_checked_at: None | str | Unset
        if isinstance(self.serving_checked_at, Unset):
            serving_checked_at = UNSET
        elif isinstance(self.serving_checked_at, datetime.datetime):
            serving_checked_at = self.serving_checked_at.isoformat()
        else:
            serving_checked_at = self.serving_checked_at

        serving_detail = self.serving_detail

        ssl_status: str | Unset = UNSET
        if not isinstance(self.ssl_status, Unset):
            ssl_status = self.ssl_status.value

        ssl_expires_at: None | str | Unset
        if isinstance(self.ssl_expires_at, Unset):
            ssl_expires_at = UNSET
        elif isinstance(self.ssl_expires_at, datetime.datetime):
            ssl_expires_at = self.ssl_expires_at.isoformat()
        else:
            ssl_expires_at = self.ssl_expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "disk_used_mb": disk_used_mb,
                "disk_limit_mb": disk_limit_mb,
                "bandwidth_mb": bandwidth_mb,
                "visits": visits,
                "bandwidth_series": bandwidth_series,
                "traffic_days": traffic_days,
                "collected_at": collected_at,
                "error_rate": error_rate,
            }
        )
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if serving_ok is not UNSET:
            field_dict["serving_ok"] = serving_ok
        if serving_checked_at is not UNSET:
            field_dict["serving_checked_at"] = serving_checked_at
        if serving_detail is not UNSET:
            field_dict["serving_detail"] = serving_detail
        if ssl_status is not UNSET:
            field_dict["ssl_status"] = ssl_status
        if ssl_expires_at is not UNSET:
            field_dict["ssl_expires_at"] = ssl_expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_error_rate import SiteErrorRate  # noqa: PLC0415
        from ..models.site_traffic_day import SiteTrafficDay  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_disk_used_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_used_mb = _parse_disk_used_mb(d.pop("disk_used_mb"))

        def _parse_disk_limit_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_limit_mb = _parse_disk_limit_mb(d.pop("disk_limit_mb"))

        def _parse_bandwidth_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bandwidth_mb = _parse_bandwidth_mb(d.pop("bandwidth_mb"))

        def _parse_visits(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        visits = _parse_visits(d.pop("visits"))

        bandwidth_series = cast(list[int], d.pop("bandwidth_series"))

        traffic_days = []
        _traffic_days = d.pop("traffic_days")
        for traffic_days_item_data in _traffic_days:
            traffic_days_item = SiteTrafficDay.from_dict(traffic_days_item_data)

            traffic_days.append(traffic_days_item)

        def _parse_collected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                collected_at_type_0 = datetime.datetime.fromisoformat(data)

                return collected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        collected_at = _parse_collected_at(d.pop("collected_at"))

        error_rate = SiteErrorRate.from_dict(d.pop("error_rate"))

        php_version = d.pop("php_version", UNSET)

        def _parse_serving_ok(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        serving_ok = _parse_serving_ok(d.pop("serving_ok", UNSET))

        def _parse_serving_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                serving_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return serving_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        serving_checked_at = _parse_serving_checked_at(d.pop("serving_checked_at", UNSET))

        serving_detail = d.pop("serving_detail", UNSET)

        _ssl_status = d.pop("ssl_status", UNSET)
        ssl_status: SiteMetricsSslStatus | Unset
        if isinstance(_ssl_status, Unset):
            ssl_status = UNSET
        else:
            ssl_status = SiteMetricsSslStatus(_ssl_status)

        def _parse_ssl_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return ssl_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ssl_expires_at = _parse_ssl_expires_at(d.pop("ssl_expires_at", UNSET))

        site_metrics = cls(
            available=available,
            disk_used_mb=disk_used_mb,
            disk_limit_mb=disk_limit_mb,
            bandwidth_mb=bandwidth_mb,
            visits=visits,
            bandwidth_series=bandwidth_series,
            traffic_days=traffic_days,
            collected_at=collected_at,
            error_rate=error_rate,
            php_version=php_version,
            serving_ok=serving_ok,
            serving_checked_at=serving_checked_at,
            serving_detail=serving_detail,
            ssl_status=ssl_status,
            ssl_expires_at=ssl_expires_at,
        )

        site_metrics.additional_properties = d
        return site_metrics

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
