from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.cdn_passthrough_reach_reading import CdnPassthroughReachReading

T = TypeVar("T", bound="CdnPassthroughReach")


@_attrs_define
class CdnPassthroughReach:
    """Whether an edge the customer runs answers for the site's domain (P6e-054): one `GET https://<host>/` with `Host:
    <domain>`, through the SSRF-fenced egress client.

        Attributes:
            host (str): The edge hostname as validated (lower case, no scheme or path).
            domain (str): The site's domain, sent as the `Host` header.
            reading (CdnPassthroughReachReading): `serves` 2xx/3xx; `error` 4xx/5xx; `private_address` not fetched, the host
                resolves to an address that is not public; `no_answer` no HTTP answer (could not ask).
            status (int | None): The HTTP status the edge answered with; `null` when there was no answer.
    """

    host: str
    domain: str
    reading: CdnPassthroughReachReading
    status: int | None

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        domain = self.domain

        reading = self.reading.value

        status: int | None
        status = self.status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "host": host,
                "domain": domain,
                "reading": reading,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        domain = d.pop("domain")

        reading = CdnPassthroughReachReading(d.pop("reading"))

        def _parse_status(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        status = _parse_status(d.pop("status"))

        cdn_passthrough_reach = cls(
            host=host,
            domain=domain,
            reading=reading,
            status=status,
        )

        return cdn_passthrough_reach
