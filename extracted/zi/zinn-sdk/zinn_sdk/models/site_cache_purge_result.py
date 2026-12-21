from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCachePurgeResult")


@_attrs_define
class SiteCachePurgeResult:
    """`purged: true` means the edge cache was cleared now. When the CDN refuses the purge for its rate limit (Cloudflare
    Free: 5 purges a minute, shared across the account), the same purge is queued to run after the vendor's Retry-After
    (usually within a minute): the answer is still 202, with `purged: false` and `queued: true`.

        Attributes:
            purged (bool):
            queued (bool | Unset): Present and true when the purge was rate-limited by the CDN and has been queued to run
                automatically, usually within a minute. Nothing to retry.
    """

    purged: bool
    queued: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purged = self.purged

        queued = self.queued

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purged": purged,
            }
        )
        if queued is not UNSET:
            field_dict["queued"] = queued

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purged = d.pop("purged")

        queued = d.pop("queued", UNSET)

        site_cache_purge_result = cls(
            purged=purged,
            queued=queued,
        )

        site_cache_purge_result.additional_properties = d
        return site_cache_purge_result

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
