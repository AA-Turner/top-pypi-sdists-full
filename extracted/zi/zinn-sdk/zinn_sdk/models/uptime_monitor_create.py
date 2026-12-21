from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_monitor_create_http_method import UptimeMonitorCreateHttpMethod
from ..models.uptime_monitor_create_kind import UptimeMonitorCreateKind
from ..models.uptime_monitor_create_record_type import UptimeMonitorCreateRecordType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.uptime_monitor_create_request_headers_item import UptimeMonitorCreateRequestHeadersItem


T = TypeVar("T", bound="UptimeMonitorCreate")


@_attrs_define
class UptimeMonitorCreate:
    """
    Attributes:
        url (str): Any public http(s) address. Stored canonicalised — userinfo stripped, fragment dropped, default port
            removed — so what is measured, cached and shown are the same string. Example: https://example.com/.
        tags (list[str] | Unset): The customer's own labels for the list filter. Trimmed and de-duplicated case-
            insensitively; more than ten, or one longer than 32 characters, is a 422.
        name (str | Unset): What to call it on screen. Blank falls back to the host. ⛔ `name`, not `label`: `label` is
            an attribute of DRF's `Field` and cannot be a serializer field name, and a read key that differs from its write
            key is worse than renaming both.
        expect_text (str | Unset): Text that must appear in the response for the check to pass. ⭐ This is what catches
            the failure a status code cannot — a site whose database has gone but whose index still answers `200` with an
            empty page.
        expect_status (int | None | Unset): Advanced: the HTTP status the check must get back to pass. Null = any
            200-399. An expected 3xx is matched on the redirect itself (it is not followed).
        timeout_seconds (int | None | Unset): Advanced: seconds before the check counts as failed. Null = 10.
        failures_before_down (int | None | Unset): retries (every check kind): failed checks in a row before the monitor
            is down and alerts go out. Null = 2. Each failed check is already confirmed from a second location before it
            counts.
        http_method (UptimeMonitorCreateHttpMethod | Unset): Advanced: the request method. HEAD reads no body, so it
            cannot be combined with `expect_text` (422). POST, PUT and PATCH (A2) may send `request_body` and never follow a
            redirect: the redirect itself is the answer. Default: UptimeMonitorCreateHttpMethod.GET.
        request_headers (list[UptimeMonitorCreateRequestHeadersItem] | Unset): A2: custom request headers, at most 10,
            each name once (case-insensitive). A header with the same name as one of ours (User-Agent, Accept, Cache-
            Control) replaces it. Host, Content-Length, Connection, Transfer-Encoding, TE, Upgrade, Keep-Alive, Trailer,
            Expect and Proxy-* are refused (422), as is a value with a line break. Values are sealed at rest and never
            returned.
        request_body (str | Unset): A2: the request body, at most 4096 UTF-8 bytes. Only POST, PUT and PATCH send a
            body; a body with GET or HEAD is refused (422).
        check_from (None | str | Unset): ISO 3166-1 alpha-2 country the second-opinion check runs from, for a site that
            answers only visitors in one country. Empty or null checks from any of our locations. ⛔ A country we cannot
            check from is refused with 422 naming the countries we can (`check_from_countries` on the list) — never a silent
            fallback to another country, which would read a geofenced site as down.
        kind (UptimeMonitorCreateKind | Unset): B: `port` or `dns` put the host (or DNS name) in `url`, plus `port` or
            `record_type`. The website-only settings (`expect_status`, a method other than GET, `request_headers`,
            `request_body`) are refused with 422 on these kinds, as is `expect_text` on a port check. A port check's host
            passes the same public-address fence as a web address. Port 25 is refused with 422
            `refusal.uptime.portNotAllowed` (our probers cannot open it). A port or DNS monitor is never linked to a hosted
            site, so it never counts toward a hosting SLA credit. Default: UptimeMonitorCreateKind.HTTP.
        port (int | None | Unset): B, the TCP port for `kind=port` (required there).
        record_type (UptimeMonitorCreateRecordType | Unset): B, the record type for `kind=dns`. With `expect_text`, one
            answer must contain it (case-insensitive, trailing dot ignored), for example an IP address or an MX host.
            Default: UptimeMonitorCreateRecordType.A.
    """

    url: str
    tags: list[str] | Unset = UNSET
    name: str | Unset = UNSET
    expect_text: str | Unset = UNSET
    expect_status: int | None | Unset = UNSET
    timeout_seconds: int | None | Unset = UNSET
    failures_before_down: int | None | Unset = UNSET
    http_method: UptimeMonitorCreateHttpMethod | Unset = UptimeMonitorCreateHttpMethod.GET
    request_headers: list[UptimeMonitorCreateRequestHeadersItem] | Unset = UNSET
    request_body: str | Unset = UNSET
    check_from: None | str | Unset = UNSET
    kind: UptimeMonitorCreateKind | Unset = UptimeMonitorCreateKind.HTTP
    port: int | None | Unset = UNSET
    record_type: UptimeMonitorCreateRecordType | Unset = UptimeMonitorCreateRecordType.A
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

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

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        port: int | None | Unset
        if isinstance(self.port, Unset):
            port = UNSET
        else:
            port = self.port

        record_type: str | Unset = UNSET
        if not isinstance(self.record_type, Unset):
            record_type = self.record_type.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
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
        if kind is not UNSET:
            field_dict["kind"] = kind
        if port is not UNSET:
            field_dict["port"] = port
        if record_type is not UNSET:
            field_dict["record_type"] = record_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_monitor_create_request_headers_item import UptimeMonitorCreateRequestHeadersItem  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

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
        http_method: UptimeMonitorCreateHttpMethod | Unset
        if isinstance(_http_method, Unset):
            http_method = UNSET
        else:
            http_method = UptimeMonitorCreateHttpMethod(_http_method)

        _request_headers = d.pop("request_headers", UNSET)
        request_headers: list[UptimeMonitorCreateRequestHeadersItem] | Unset = UNSET
        if _request_headers is not UNSET:
            request_headers = []
            for request_headers_item_data in _request_headers:
                request_headers_item = UptimeMonitorCreateRequestHeadersItem.from_dict(request_headers_item_data)

                request_headers.append(request_headers_item)

        request_body = d.pop("request_body", UNSET)

        def _parse_check_from(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        check_from = _parse_check_from(d.pop("check_from", UNSET))

        _kind = d.pop("kind", UNSET)
        kind: UptimeMonitorCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = UptimeMonitorCreateKind(_kind)

        def _parse_port(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        port = _parse_port(d.pop("port", UNSET))

        _record_type = d.pop("record_type", UNSET)
        record_type: UptimeMonitorCreateRecordType | Unset
        if isinstance(_record_type, Unset):
            record_type = UNSET
        else:
            record_type = UptimeMonitorCreateRecordType(_record_type)

        uptime_monitor_create = cls(
            url=url,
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
            kind=kind,
            port=port,
            record_type=record_type,
        )

        uptime_monitor_create.additional_properties = d
        return uptime_monitor_create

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
