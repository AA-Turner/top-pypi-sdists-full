from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteCapacityBreakdown")


@_attrs_define
class SiteCapacityBreakdown:
    """`used`, split by the site status holding each slot — the answer to "what are my occupied slots actually holding?".
    Keys are `SiteStatus` values; the counts sum to `used` exactly.

    ⛔ **`used` is true and incomplete without this.** Every status except `deleted` occupies a slot, deliberately: a
    failed build is retriable and a suspended site's content is retained on disk, so both keep their capacity. Measured
    on production 2026-08-21 through a real customer's own session: `used: 37` — active 15, failed 14, deleting 8. **22
    of 37 occupied slots were not running sites**, and a customer at their cap who deletes one to make room gets nothing
    until the purge completes seven days later. Render this, or the figure you show is correct and misleading.

    Empty `{}` when the figures are undisclosed or the grant is unlimited (there is no total to explain). A status with
    no sites is **omitted**, never sent as `0`, so a client can render one clause per key without composing "and 0
    failed".

        Example:
            {'active': 15, 'failed': 13, 'deleting': 8, 'provisioning': 1}

    """

    additional_properties: dict[str, int] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_capacity_breakdown = cls()

        site_capacity_breakdown.additional_properties = d
        return site_capacity_breakdown

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> int:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: int) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
