from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteErrorRate")


@_attrs_define
class SiteErrorRate:
    """HTTP and PHP errors for one site over the newest closed collection window (#626).

    What `features/uptime-monitoring` sells: *"HTTP and PHP errors captured per site, so a fatal from a bad plugin
    update or a broken deploy surfaces as an error rate rather than as a customer complaint days later."*

    **It is a rate, so the denominator ships with it.** `requests_total` is the number of requests the same window
    served; 40 fatals against 4,000,000 requests and 40 against 40 are the same count and opposite emergencies. Never
    compute a rate against a denominator taken from a different window.

    **Fatals and non-fatals are counted separately.** `php_fatal` is what took a page down (`PHP Fatal error` / `Parse
    error`); `php_error` is warnings, notices and deprecations. A site can serve correctly for years while emitting the
    latter, so folding them together would raise an alarm on almost every site.

    Counts are `null` — never `0` — when nothing has been collected. A zero asserts "this site threw no errors", which
    no absent sample supports, and it renders as a healthy site.

    Collected asynchronously off the request path, with its own `available` flag independent of the parent envelope's:
    the error collector and the usage collector are different producers and either can be live while the other is not.

        Attributes:
            available (bool): Whether an error-rate sample exists for this site yet.
            window_start (datetime.datetime | None):
            window_end (datetime.datetime | None):
            requests_total (int | None): Requests served in the window — the denominator for the rate.
            http_4xx (int | None):
            http_5xx (int | None):
            php_fatal (int | None): PHP fatal/parse errors — the "bad plugin update" signal.
            php_error (int | None): PHP warnings/notices/deprecations. Counted apart from fatals.
            error_rate_ppm (int | None): Failed requests (5xx + PHP fatals) per **million** requests. An integer in ppm
                rather than a float percentage so every threshold comparison is exact.

                `null` when the window served no requests: a silent site has no error *rate*, and reporting `0` would render it
                as perfectly healthy.
    """

    available: bool
    window_start: datetime.datetime | None
    window_end: datetime.datetime | None
    requests_total: int | None
    http_4xx: int | None
    http_5xx: int | None
    php_fatal: int | None
    php_error: int | None
    error_rate_ppm: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        window_start: None | str
        if isinstance(self.window_start, datetime.datetime):
            window_start = self.window_start.isoformat()
        else:
            window_start = self.window_start

        window_end: None | str
        if isinstance(self.window_end, datetime.datetime):
            window_end = self.window_end.isoformat()
        else:
            window_end = self.window_end

        requests_total: int | None
        requests_total = self.requests_total

        http_4xx: int | None
        http_4xx = self.http_4xx

        http_5xx: int | None
        http_5xx = self.http_5xx

        php_fatal: int | None
        php_fatal = self.php_fatal

        php_error: int | None
        php_error = self.php_error

        error_rate_ppm: int | None
        error_rate_ppm = self.error_rate_ppm

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "window_start": window_start,
                "window_end": window_end,
                "requests_total": requests_total,
                "http_4xx": http_4xx,
                "http_5xx": http_5xx,
                "php_fatal": php_fatal,
                "php_error": php_error,
                "error_rate_ppm": error_rate_ppm,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        def _parse_window_start(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                window_start_type_0 = datetime.datetime.fromisoformat(data)

                return window_start_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        window_start = _parse_window_start(d.pop("window_start"))

        def _parse_window_end(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                window_end_type_0 = datetime.datetime.fromisoformat(data)

                return window_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        window_end = _parse_window_end(d.pop("window_end"))

        def _parse_requests_total(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        requests_total = _parse_requests_total(d.pop("requests_total"))

        def _parse_http_4xx(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_4xx = _parse_http_4xx(d.pop("http_4xx"))

        def _parse_http_5xx(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        http_5xx = _parse_http_5xx(d.pop("http_5xx"))

        def _parse_php_fatal(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        php_fatal = _parse_php_fatal(d.pop("php_fatal"))

        def _parse_php_error(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        php_error = _parse_php_error(d.pop("php_error"))

        def _parse_error_rate_ppm(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        error_rate_ppm = _parse_error_rate_ppm(d.pop("error_rate_ppm"))

        site_error_rate = cls(
            available=available,
            window_start=window_start,
            window_end=window_end,
            requests_total=requests_total,
            http_4xx=http_4xx,
            http_5xx=http_5xx,
            php_fatal=php_fatal,
            php_error=php_error,
            error_rate_ppm=error_rate_ppm,
        )

        site_error_rate.additional_properties = d
        return site_error_rate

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
