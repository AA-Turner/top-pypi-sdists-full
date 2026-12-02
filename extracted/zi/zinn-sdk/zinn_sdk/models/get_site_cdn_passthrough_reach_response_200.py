from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_passthrough_reach import CdnPassthroughReach


T = TypeVar("T", bound="GetSiteCdnPassthroughReachResponse200")


@_attrs_define
class GetSiteCdnPassthroughReachResponse200:
    """
    Attributes:
        data (CdnPassthroughReach): Whether an edge the customer runs answers for the site's domain (P6e-054): one `GET
            https://<host>/` with `Host: <domain>`, through the SSRF-fenced egress client.
    """

    data: CdnPassthroughReach

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_passthrough_reach import CdnPassthroughReach  # noqa: PLC0415

        d = dict(src_dict)
        data = CdnPassthroughReach.from_dict(d.pop("data"))

        get_site_cdn_passthrough_reach_response_200 = cls(
            data=data,
        )

        return get_site_cdn_passthrough_reach_response_200
